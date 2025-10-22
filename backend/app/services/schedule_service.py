"""Schedule service."""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schedule import ScheduledMessage
from app.schemas.schedule import (
    ScheduleCreate,
    ScheduleFilter,
    ScheduleResponse,
    ScheduleUpdate,
)
from app.utils.exceptions import BadRequestException, NotFoundException

logger = logging.getLogger(__name__)


class ScheduleService:
    """Schedule service for managing scheduled messages."""

    def __init__(self, db: AsyncSession, user_id: UUID):
        self.db = db
        self.user_id = user_id

    async def create_schedule(self, schedule_data: ScheduleCreate) -> ScheduleResponse:
        """Create a new scheduled message."""
        # Validate schedule type
        if schedule_data.schedule_type not in ["once", "recurring"]:
            raise BadRequestException("schedule_type must be 'once' or 'recurring'")

        # Validate recurrence pattern for recurring schedules
        if schedule_data.schedule_type == "recurring":
            if not schedule_data.recurrence_pattern:
                raise BadRequestException(
                    "recurrence_pattern is required for recurring schedules"
                )
            if schedule_data.recurrence_pattern.freq not in ["daily", "weekly", "monthly"]:
                raise BadRequestException(
                    "recurrence_pattern.freq must be 'daily', 'weekly', or 'monthly'"
                )

        # Validate scheduled time is in the future
        if schedule_data.scheduled_at <= datetime.utcnow():
            raise BadRequestException("scheduled_at must be in the future")

        # Create scheduled message
        scheduled_message = ScheduledMessage(
            user_id=self.user_id,
            message_template=schedule_data.message_template,
            recipients=[r.model_dump() for r in schedule_data.recipients],
            schedule_type=schedule_data.schedule_type,
            scheduled_at=schedule_data.scheduled_at,
            timezone=schedule_data.timezone,
            recurrence_pattern=(
                schedule_data.recurrence_pattern.model_dump()
                if schedule_data.recurrence_pattern
                else None
            ),
            status="pending",
            total_recipients=len(schedule_data.recipients),
        )

        self.db.add(scheduled_message)
        await self.db.commit()
        await self.db.refresh(scheduled_message)

        logger.info(f"Created schedule {scheduled_message.id} for user {self.user_id}")

        return self._to_response(scheduled_message)

    async def get_schedules(
        self,
        filters: ScheduleFilter
    ) -> tuple[List[ScheduleResponse], int]:
        """Get list of scheduled messages with filters."""
        # Build query
        query = select(ScheduledMessage).where(ScheduledMessage.user_id == self.user_id)

        # Apply filters
        if filters.status:
            query = query.where(ScheduledMessage.status == filters.status)

        if filters.schedule_type:
            query = query.where(ScheduledMessage.schedule_type == filters.schedule_type)

        # Count total
        count_query = query.with_only_columns(
            select([ScheduledMessage.id]).select_from(ScheduledMessage)
        )
        total_result = await self.db.execute(count_query)
        total = len(total_result.fetchall())

        # Apply pagination and ordering
        query = query.order_by(ScheduledMessage.scheduled_at.desc())
        query = query.offset(filters.offset).limit(filters.limit)

        # Execute query
        result = await self.db.execute(query)
        schedules = result.scalars().all()

        return [self._to_response(schedule) for schedule in schedules], total

    async def get_schedule_by_id(self, schedule_id: UUID) -> ScheduleResponse:
        """Get specific schedule by ID."""
        result = await self.db.execute(
            select(ScheduledMessage).where(
                ScheduledMessage.id == schedule_id,
                ScheduledMessage.user_id == self.user_id
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        return self._to_response(schedule)

    async def update_schedule(
        self,
        schedule_id: UUID,
        schedule_data: ScheduleUpdate
    ) -> ScheduleResponse:
        """Update an existing schedule."""
        result = await self.db.execute(
            select(ScheduledMessage).where(
                ScheduledMessage.id == schedule_id,
                ScheduledMessage.user_id == self.user_id
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        # Only allow updates if status is pending or paused
        if schedule.status not in ["pending", "paused"]:
            raise BadRequestException(
                "Can only update schedules with status 'pending' or 'paused'"
            )

        # Update fields
        if schedule_data.message_template is not None:
            schedule.message_template = schedule_data.message_template

        if schedule_data.recipients is not None:
            schedule.recipients = [r.model_dump() for r in schedule_data.recipients]
            schedule.total_recipients = len(schedule_data.recipients)

        if schedule_data.scheduled_at is not None:
            # Validate scheduled time is in the future
            if schedule_data.scheduled_at <= datetime.utcnow():
                raise BadRequestException("scheduled_at must be in the future")
            schedule.scheduled_at = schedule_data.scheduled_at

        if schedule_data.timezone is not None:
            schedule.timezone = schedule_data.timezone

        if schedule_data.recurrence_pattern is not None:
            # Validate recurrence pattern if schedule is recurring
            if schedule.schedule_type == "recurring":
                if schedule_data.recurrence_pattern.freq not in [
                    "daily",
                    "weekly",
                    "monthly",
                ]:
                    raise BadRequestException(
                        "recurrence_pattern.freq must be 'daily', 'weekly', or 'monthly'"
                    )
            schedule.recurrence_pattern = schedule_data.recurrence_pattern.model_dump()

        await self.db.commit()
        await self.db.refresh(schedule)

        logger.info(f"Updated schedule {schedule_id} for user {self.user_id}")

        return self._to_response(schedule)

    async def cancel_schedule(self, schedule_id: UUID) -> ScheduleResponse:
        """Cancel a scheduled message."""
        result = await self.db.execute(
            select(ScheduledMessage).where(
                ScheduledMessage.id == schedule_id,
                ScheduledMessage.user_id == self.user_id
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        # Only allow cancellation if status is pending or paused
        if schedule.status not in ["pending", "paused"]:
            raise BadRequestException(
                "Can only cancel schedules with status 'pending' or 'paused'"
            )

        schedule.status = "cancelled"
        await self.db.commit()
        await self.db.refresh(schedule)

        logger.info(f"Cancelled schedule {schedule_id} for user {self.user_id}")

        return self._to_response(schedule)

    async def pause_schedule(self, schedule_id: UUID) -> ScheduleResponse:
        """Pause a scheduled message."""
        result = await self.db.execute(
            select(ScheduledMessage).where(
                ScheduledMessage.id == schedule_id,
                ScheduledMessage.user_id == self.user_id
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        # Only allow pausing if status is pending
        if schedule.status != "pending":
            raise BadRequestException("Can only pause schedules with status 'pending'")

        schedule.status = "paused"
        await self.db.commit()
        await self.db.refresh(schedule)

        logger.info(f"Paused schedule {schedule_id} for user {self.user_id}")

        return self._to_response(schedule)

    async def resume_schedule(self, schedule_id: UUID) -> ScheduleResponse:
        """Resume a paused scheduled message."""
        result = await self.db.execute(
            select(ScheduledMessage).where(
                ScheduledMessage.id == schedule_id,
                ScheduledMessage.user_id == self.user_id
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        # Only allow resuming if status is paused
        if schedule.status != "paused":
            raise BadRequestException("Can only resume schedules with status 'paused'")

        # Validate scheduled time is still in the future
        if schedule.scheduled_at <= datetime.utcnow():
            raise BadRequestException(
                "Cannot resume schedule - scheduled_at is in the past"
            )

        schedule.status = "pending"
        await self.db.commit()
        await self.db.refresh(schedule)

        logger.info(f"Resumed schedule {schedule_id} for user {self.user_id}")

        return self._to_response(schedule)

    async def mark_schedule_as_sent(
        self,
        schedule_id: UUID,
        sent_count: int,
        failed_count: int,
        error_message: Optional[str] = None
    ) -> ScheduleResponse:
        """Mark a schedule as sent (used internally by scheduler)."""
        result = await self.db.execute(
            select(ScheduledMessage).where(ScheduledMessage.id == schedule_id)
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        schedule.status = "sent" if failed_count == 0 else "failed"
        schedule.sent_count = sent_count
        schedule.failed_count = failed_count
        schedule.sent_at = datetime.utcnow()
        if error_message:
            schedule.error_message = error_message

        await self.db.commit()
        await self.db.refresh(schedule)

        logger.info(
            f"Marked schedule {schedule_id} as {schedule.status} "
            f"(sent: {sent_count}, failed: {failed_count})"
        )

        return self._to_response(schedule)

    def _to_response(self, schedule: ScheduledMessage) -> ScheduleResponse:
        """Convert ScheduledMessage model to ScheduleResponse schema."""
        from app.schemas.schedule import Recipient, RecurrencePattern

        return ScheduleResponse(
            id=schedule.id,
            message_template=schedule.message_template,
            recipients=[Recipient(**r) for r in schedule.recipients],
            schedule_type=schedule.schedule_type,
            scheduled_at=schedule.scheduled_at,
            timezone=schedule.timezone,
            recurrence_pattern=(
                RecurrencePattern(**schedule.recurrence_pattern)
                if schedule.recurrence_pattern
                else None
            ),
            status=schedule.status,
            sent_count=schedule.sent_count,
            failed_count=schedule.failed_count,
            total_recipients=schedule.total_recipients or 0,
            created_at=schedule.created_at,
            updated_at=schedule.updated_at,
        )
