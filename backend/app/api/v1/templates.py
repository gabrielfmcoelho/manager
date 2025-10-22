"""Template endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.postgres import get_db
from app.dependencies import get_current_user
from app.models.template import MessageTemplate
from app.models.user import User
from app.schemas.common import PaginatedResponse, PaginationMeta, Response
from app.schemas.template import (
    TemplateCreate,
    TemplateFilter,
    TemplateResponse,
    TemplateUpdate,
)
from app.utils.exceptions import NotFoundException

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("/", response_model=PaginatedResponse[TemplateResponse])
async def list_templates(
    category: str | None = Query(None, description="Filter by category"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    search: str | None = Query(None, description="Search in template name or content"),
    limit: int = Query(25, ge=1, le=100, description="Number of results per page"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List templates.

    Returns a paginated list of message templates with optional filtering
    by category, active status, and search query.
    """
    try:
        # Build query
        query = select(MessageTemplate).where(
            MessageTemplate.user_id == current_user.id
        )

        if category:
            query = query.where(MessageTemplate.category == category)
        if is_active is not None:
            query = query.where(MessageTemplate.is_active == is_active)
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    MessageTemplate.name.ilike(search_pattern),
                    MessageTemplate.content.ilike(search_pattern),
                )
            )

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        query = query.limit(limit).offset(offset).order_by(
            MessageTemplate.created_at.desc()
        )

        # Execute query
        result = await db.execute(query)
        templates = result.scalars().all()

        # Convert to response schema
        template_list = [TemplateResponse.model_validate(t) for t in templates]

        return PaginatedResponse(
            code="SUCCESS",
            message="Templates retrieved successfully",
            data=template_list,
            pagination=PaginationMeta(
                limit=limit,
                offset=offset,
                total=total,
                has_more=offset + len(template_list) < total,
            ),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving templates: {str(e)}",
        )


@router.post("/", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    template_data: TemplateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create template.

    Creates a new message template that can be reused for sending messages
    or scheduling campaigns.
    """
    try:
        # Check if template name already exists for this user
        existing = await db.execute(
            select(MessageTemplate).where(
                and_(
                    MessageTemplate.user_id == current_user.id,
                    MessageTemplate.name == template_data.name,
                )
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Template with this name already exists",
            )

        # Create template
        template = MessageTemplate(
            user_id=current_user.id,
            name=template_data.name,
            content=template_data.content,
            variables=template_data.variables,
            category=template_data.category,
            usage_count=0,
            is_active=True,
        )

        db.add(template)
        await db.commit()
        await db.refresh(template)

        return TemplateResponse.model_validate(template)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating template: {str(e)}",
        )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get template details.

    Returns detailed information about a specific message template.
    """
    try:
        result = await db.execute(
            select(MessageTemplate).where(
                and_(
                    MessageTemplate.id == template_id,
                    MessageTemplate.user_id == current_user.id,
                )
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        return TemplateResponse.model_validate(template)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving template: {str(e)}",
        )


@router.patch("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    template_data: TemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update template.

    Updates the content, metadata, or status of a message template.
    """
    try:
        result = await db.execute(
            select(MessageTemplate).where(
                and_(
                    MessageTemplate.id == template_id,
                    MessageTemplate.user_id == current_user.id,
                )
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        # Check if new name conflicts with existing templates
        if template_data.name is not None and template_data.name != template.name:
            existing = await db.execute(
                select(MessageTemplate).where(
                    and_(
                        MessageTemplate.user_id == current_user.id,
                        MessageTemplate.name == template_data.name,
                        MessageTemplate.id != template_id,
                    )
                )
            )
            if existing.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Template with this name already exists",
                )

        # Update fields
        if template_data.name is not None:
            template.name = template_data.name
        if template_data.content is not None:
            template.content = template_data.content
        if template_data.variables is not None:
            template.variables = template_data.variables
        if template_data.category is not None:
            template.category = template_data.category
        if template_data.is_active is not None:
            template.is_active = template_data.is_active

        await db.commit()
        await db.refresh(template)

        return TemplateResponse.model_validate(template)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating template: {str(e)}",
        )


@router.delete("/{template_id}", response_model=Response)
async def delete_template(
    template_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete template.

    Permanently deletes a message template.
    This action cannot be undone.
    """
    try:
        result = await db.execute(
            select(MessageTemplate).where(
                and_(
                    MessageTemplate.id == template_id,
                    MessageTemplate.user_id == current_user.id,
                )
            )
        )
        template = result.scalar_one_or_none()

        if not template:
            raise NotFoundException("Template not found")

        await db.delete(template)
        await db.commit()

        return Response(
            code="SUCCESS",
            message="Template deleted successfully",
            data={"template_id": str(template_id)},
        )
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting template: {str(e)}",
        )
