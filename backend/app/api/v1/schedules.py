"""Schedule endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.postgres import get_db
from app.dependencies import get_current_user
from app.models.schedule import ScheduledMessage
from app.models.user import User
from app.schemas.common import PaginatedResponse, PaginationMeta, Response
from app.schemas.schedule import (
    ScheduleCreate,
    ScheduleFilter,
    ScheduleResponse,
    ScheduleUpdate,
)
from app.utils.exceptions import NotFoundException

router = APIRouter(prefix="/schedules", tags=["Schedules"])


@router.get("/", response_model=PaginatedResponse[ScheduleResponse])
async def list_schedules(
    status_filter: str | None = Query(None, description="Filter by status", alias="status"),
    schedule_type: str | None = Query(None, description="Filter by schedule type"),
    limit: int = Query(25, ge=1, le=100, description="Number of results per page"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List schedules.

    Returns a paginated list of scheduled messages with optional filtering
    by status and schedule type.
    """
    try:
        # Build query
        query = select(ScheduledMessage).where(
            ScheduledMessage.user_id == current_user.id
        )

        if status_filter:
            query = query.where(ScheduledMessage.status == status_filter)
        if schedule_type:
            query = query.where(ScheduledMessage.schedule_type == schedule_type)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        query = query.limit(limit).offset(offset).order_by(
            ScheduledMessage.created_at.desc()
        )

        # Execute query
        result = await db.execute(query)
        schedules = result.scalars().all()

        # Convert to response schema
        schedule_list = [ScheduleResponse.model_validate(s) for s in schedules]

        return PaginatedResponse(
            code="SUCCESS",
            message="Schedules retrieved successfully",
            data=schedule_list,
            pagination=PaginationMeta(
                limit=limit,
                offset=offset,
                total=total,
                has_more=offset + len(schedule_list) < total,
            ),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving schedules: {str(e)}",
        )


@router.post("/", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    schedule_data: ScheduleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create schedule.

    Creates a new scheduled message with the specified recipients,
    message template, and scheduling configuration.
    """
    try:
        # Create schedule
        schedule = ScheduledMessage(
            user_id=current_user.id,
            message_template=schedule_data.message_template,
            recipients=[r.model_dump() for r in schedule_data.recipients],
            schedule_type=schedule_data.schedule_type,
            scheduled_at=schedule_data.scheduled_at,
            timezone=schedule_data.timezone,
            recurrence_pattern=schedule_data.recurrence_pattern.model_dump() if schedule_data.recurrence_pattern else None,
            status="pending",
            total_recipients=len(schedule_data.recipients),
        )

        db.add(schedule)
        await db.commit()
        await db.refresh(schedule)

        return ScheduleResponse.model_validate(schedule)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating schedule: {str(e)}",
        )


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get schedule details.

    Returns detailed information about a specific scheduled message.
    """
    try:
        result = await db.execute(
            select(ScheduledMessage).where(
                and_(
                    ScheduledMessage.id == schedule_id,
                    ScheduledMessage.user_id == current_user.id,
                )
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        return ScheduleResponse.model_validate(schedule)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving schedule: {str(e)}",
        )


@router.patch("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: UUID,
    schedule_data: ScheduleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update schedule.

    Updates the configuration of a scheduled message.
    Only pending schedules can be updated.
    """
    try:
        result = await db.execute(
            select(ScheduledMessage).where(
                and_(
                    ScheduledMessage.id == schedule_id,
                    ScheduledMessage.user_id == current_user.id,
                )
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        if schedule.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only update pending schedules",
            )

        # Update fields
        if schedule_data.message_template is not None:
            schedule.message_template = schedule_data.message_template
        if schedule_data.recipients is not None:
            schedule.recipients = [r.model_dump() for r in schedule_data.recipients]
            schedule.total_recipients = len(schedule_data.recipients)
        if schedule_data.scheduled_at is not None:
            schedule.scheduled_at = schedule_data.scheduled_at
        if schedule_data.timezone is not None:
            schedule.timezone = schedule_data.timezone
        if schedule_data.recurrence_pattern is not None:
            schedule.recurrence_pattern = schedule_data.recurrence_pattern.model_dump()

        await db.commit()
        await db.refresh(schedule)

        return ScheduleResponse.model_validate(schedule)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating schedule: {str(e)}",
        )


@router.delete("/{schedule_id}", response_model=Response)
async def cancel_schedule(
    schedule_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Cancel schedule.

    Cancels a scheduled message. Once cancelled, the schedule
    cannot be reactivated.
    """
    try:
        result = await db.execute(
            select(ScheduledMessage).where(
                and_(
                    ScheduledMessage.id == schedule_id,
                    ScheduledMessage.user_id == current_user.id,
                )
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        if schedule.status in ["completed", "cancelled"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel {schedule.status} schedule",
            )

        # Update status to cancelled
        schedule.status = "cancelled"
        await db.commit()

        return Response(
            code="SUCCESS",
            message="Schedule cancelled successfully",
            data={"schedule_id": str(schedule_id)},
        )
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error cancelling schedule: {str(e)}",
        )


@router.post("/{schedule_id}/pause", response_model=Response)
async def pause_resume_schedule(
    schedule_id: UUID,
    pause: bool = Query(..., description="True to pause, False to resume"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Pause or resume schedule.

    Temporarily pauses or resumes a scheduled message.
    Only active or paused schedules can be toggled.
    """
    try:
        result = await db.execute(
            select(ScheduledMessage).where(
                and_(
                    ScheduledMessage.id == schedule_id,
                    ScheduledMessage.user_id == current_user.id,
                )
            )
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            raise NotFoundException("Schedule not found")

        if pause:
            if schedule.status != "pending":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Can only pause pending schedules",
                )
            schedule.status = "paused"
            message = "Schedule paused successfully"
        else:
            if schedule.status != "paused":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Can only resume paused schedules",
                )
            schedule.status = "pending"
            message = "Schedule resumed successfully"

        await db.commit()

        return Response(
            code="SUCCESS",
            message=message,
            data={"schedule_id": str(schedule_id), "status": schedule.status},
        )
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating schedule status: {str(e)}",
        )
