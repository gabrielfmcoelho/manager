"""Template service."""

import logging
import re
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.template import MessageTemplate
from app.schemas.template import (
    TemplateCreate,
    TemplateFilter,
    TemplateResponse,
    TemplateUpdate,
)
from app.utils.exceptions import BadRequestException, ConflictException, NotFoundException

logger = logging.getLogger(__name__)


class TemplateService:
    """Template service for managing message templates."""

    def __init__(self, db: AsyncSession, user_id: UUID):
        self.db = db
        self.user_id = user_id

    async def create_template(self, template_data: TemplateCreate) -> TemplateResponse:
        """Create a new message template."""
        # Check if template name already exists for this user
        existing = await self._get_template_by_name(template_data.name)
        if existing:
            raise ConflictException(
                f"Template with name '{template_data.name}' already exists"
            )

        # Extract variables from content if not provided
        variables = template_data.variables
        if not variables:
            variables = self._extract_variables(template_data.content)

        # Create template
        template = MessageTemplate(
            user_id=self.user_id,
            name=template_data.name,
            content=template_data.content,
            variables=variables,
            category=template_data.category,
        )

        self.db.add(template)
        await self.db.commit()
        await self.db.refresh(template)

        logger.info(f"Created template {template.id} for user {self.user_id}")

        return self._to_response(template)

    async def get_templates(
        self,
        filters: TemplateFilter
    ) -> tuple[List[TemplateResponse], int]:
        """Get list of templates with filters."""
        # Build query
        query = select(MessageTemplate).where(MessageTemplate.user_id == self.user_id)

        # Apply filters
        if filters.category:
            query = query.where(MessageTemplate.category == filters.category)

        if filters.is_active is not None:
            query = query.where(MessageTemplate.is_active == filters.is_active)

        if filters.search:
            search_pattern = f"%{filters.search}%"
            query = query.where(
                or_(
                    MessageTemplate.name.ilike(search_pattern),
                    MessageTemplate.content.ilike(search_pattern),
                )
            )

        # Count total
        count_query = select(func.count()).select_from(
            query.subquery()
        )
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply pagination and ordering
        query = query.order_by(MessageTemplate.created_at.desc())
        query = query.offset(filters.offset).limit(filters.limit)

        # Execute query
        result = await self.db.execute(query)
        templates = result.scalars().all()

        return [self._to_response(template) for template in templates], total

    async def get_template_by_id(self, template_id: UUID) -> TemplateResponse:
        """Get specific template by ID."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.id == template_id,
                MessageTemplate.user_id == self.user_id
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        return self._to_response(template)

    async def update_template(
        self,
        template_id: UUID,
        template_data: TemplateUpdate
    ) -> TemplateResponse:
        """Update an existing template."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.id == template_id,
                MessageTemplate.user_id == self.user_id
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        # Check if new name conflicts with existing templates
        if template_data.name is not None and template_data.name != template.name:
            existing = await self._get_template_by_name(template_data.name)
            if existing and existing.id != template_id:
                raise ConflictException(
                    f"Template with name '{template_data.name}' already exists"
                )
            template.name = template_data.name

        # Update content and re-extract variables
        if template_data.content is not None:
            template.content = template_data.content
            # Re-extract variables if not explicitly provided
            if template_data.variables is None:
                template.variables = self._extract_variables(template_data.content)

        # Update variables if provided
        if template_data.variables is not None:
            template.variables = template_data.variables

        # Update other fields
        if template_data.category is not None:
            template.category = template_data.category

        if template_data.is_active is not None:
            template.is_active = template_data.is_active

        await self.db.commit()
        await self.db.refresh(template)

        logger.info(f"Updated template {template_id} for user {self.user_id}")

        return self._to_response(template)

    async def delete_template(self, template_id: UUID) -> bool:
        """Delete a template."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.id == template_id,
                MessageTemplate.user_id == self.user_id
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        await self.db.delete(template)
        await self.db.commit()

        logger.info(f"Deleted template {template_id} for user {self.user_id}")

        return True

    async def render_template(
        self,
        template_id: UUID,
        variables: Dict[str, str]
    ) -> str:
        """Render template by replacing variables with provided values."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.id == template_id,
                MessageTemplate.user_id == self.user_id
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        if not template.is_active:
            raise BadRequestException("Template is not active")

        # Render template content
        rendered_content = template.content

        # Check if all required variables are provided
        template_variables = template.variables or []
        missing_variables = [
            var for var in template_variables if var not in variables
        ]

        if missing_variables:
            raise BadRequestException(
                f"Missing required variables: {', '.join(missing_variables)}"
            )

        # Replace variables in content
        for var_name, var_value in variables.items():
            # Support multiple variable formats: {{var}}, {var}, $var
            patterns = [
                f"{{{{{var_name}}}}}",  # {{var}}
                f"{{{var_name}}}",      # {var}
                f"${var_name}",         # $var
            ]
            for pattern in patterns:
                rendered_content = rendered_content.replace(pattern, str(var_value))

        # Increment usage count
        template.usage_count += 1
        await self.db.commit()

        logger.info(f"Rendered template {template_id} for user {self.user_id}")

        return rendered_content

    async def get_template_by_name(self, name: str) -> Optional[TemplateResponse]:
        """Get template by name."""
        template = await self._get_template_by_name(name)
        if not template:
            return None
        return self._to_response(template)

    async def increment_usage_count(self, template_id: UUID) -> None:
        """Increment template usage count."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.id == template_id,
                MessageTemplate.user_id == self.user_id
            )
        )
        template = result.scalar_one_or_none()

        if template:
            template.usage_count += 1
            await self.db.commit()

    async def get_popular_templates(self, limit: int = 10) -> List[TemplateResponse]:
        """Get most used templates."""
        query = (
            select(MessageTemplate)
            .where(
                MessageTemplate.user_id == self.user_id,
                MessageTemplate.is_active == True
            )
            .order_by(MessageTemplate.usage_count.desc())
            .limit(limit)
        )

        result = await self.db.execute(query)
        templates = result.scalars().all()

        return [self._to_response(template) for template in templates]

    async def get_categories(self) -> List[str]:
        """Get list of all template categories for the user."""
        query = (
            select(MessageTemplate.category)
            .where(
                MessageTemplate.user_id == self.user_id,
                MessageTemplate.category.isnot(None)
            )
            .distinct()
        )

        result = await self.db.execute(query)
        categories = [row[0] for row in result.fetchall()]

        return sorted(categories)

    async def _get_template_by_name(self, name: str) -> Optional[MessageTemplate]:
        """Get template by name (internal method)."""
        result = await self.db.execute(
            select(MessageTemplate).where(
                MessageTemplate.user_id == self.user_id,
                MessageTemplate.name == name
            )
        )
        return result.scalar_one_or_none()

    def _extract_variables(self, content: str) -> List[str]:
        """Extract variable names from template content."""
        variables = set()

        # Pattern for {{variable}}
        variables.update(re.findall(r"\{\{(\w+)\}\}", content))

        # Pattern for {variable}
        variables.update(re.findall(r"\{(\w+)\}", content))

        # Pattern for $variable
        variables.update(re.findall(r"\$(\w+)", content))

        return sorted(list(variables))

    def _to_response(self, template: MessageTemplate) -> TemplateResponse:
        """Convert MessageTemplate model to TemplateResponse schema."""
        return TemplateResponse(
            id=template.id,
            name=template.name,
            content=template.content,
            variables=template.variables,
            category=template.category,
            usage_count=template.usage_count,
            is_active=template.is_active,
            created_at=template.created_at.isoformat(),
            updated_at=template.updated_at.isoformat(),
        )
