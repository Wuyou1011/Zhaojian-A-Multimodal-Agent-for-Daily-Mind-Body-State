from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import ActionSession, Consent, SupportRequest, Warning
from routers.action import compute_correlation

router = APIRouter(prefix="/support", tags=["心理支持与授权"])

# 5.3 校园心理支持资源入口（演示数据，真实老师资料和预约状态按实际接入展示）
CAMPUS_RESOURCES = [
    {
        "name": "学校心理咨询中心",
        "description": "提供免费、保密的一对一心理咨询，可线上或线下预约。",
        "contact": "请以学校官网公布的电话和预约系统为准",
        "note": "演示数据",
    },
    {
        "name": "班主任 / 辅导员关怀入口",
        "description": "你可以主动授权老师查看你的状态摘要，老师会在你允许的范围内跟进。",
        "contact": "在下方发起授权后，老师即可看到你共享的内容",
        "note": "需学生主动授权",
    },
    {
        "name": "24 小时心理援助热线",
        "description": "当你需要立刻有人聊聊时，可拨打全国心理援助热线。",
        "contact": "400-161-9995（演示号码，请以实际公布为准）",
        "note": "演示数据",
    },
]


def has_consent(db: Session, student_username: str, teacher_username: str) -> bool:
    """老师是否仍拥有该学生的有效授权（撤回后立即失效）。"""
    consent = (
        db.query(Consent)
        .filter(
            Consent.student_username == student_username,
            Consent.teacher_username == teacher_username,
        )
        .order_by(Consent.id.desc())
        .first()
    )
    return consent is not None and consent.status == "granted"


def request_to_dict(r: SupportRequest) -> dict:
    return {
        "id": r.id,
        "student_username": r.student_username,
        "content": r.content,
        "status": r.status,
        "teacher_note": r.teacher_note,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
    }


def session_summary(s: ActionSession) -> dict:
    return {
        "category": s.category,
        "action_name": s.action_name,
        "duration": s.duration,
        "status": s.status,
        "feedback": s.feedback,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


# 5.3 校园心理支持资源入口
@router.get("/resources")
def list_resources():
    return {"msg": "查询成功", "data": CAMPUS_RESOURCES}


class SupportRequestForm(BaseModel):
    student_username: str
    content: str


# 5.3 学生主动提交心理支持 / 求助请求
@router.post("/request")
def create_request(form: SupportRequestForm, db: Session = Depends(get_db)):
    if not form.content.strip():
        raise HTTPException(status_code=400, detail="请填写求助内容")
    req = SupportRequest(
        student_username=form.student_username,
        content=form.content.strip(),
        status="待查看",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"msg": "求助请求已提交", "data": request_to_dict(req)}


# 学生查看自己提交的请求
@router.get("/requests/{student_username}")
def get_my_requests(student_username: str, db: Session = Depends(get_db)):
    reqs = (
        db.query(SupportRequest)
        .filter(SupportRequest.student_username == student_username)
        .order_by(SupportRequest.id.desc())
        .all()
    )
    return {"msg": "查询成功", "count": len(reqs), "data": [request_to_dict(r) for r in reqs]}


class ConsentForm(BaseModel):
    student_username: str
    teacher_username: str


# 5.3 学生授权老师查看
@router.post("/consent")
def grant_consent(form: ConsentForm, db: Session = Depends(get_db)):
    existing = (
        db.query(Consent)
        .filter(
            Consent.student_username == form.student_username,
            Consent.teacher_username == form.teacher_username,
        )
        .order_by(Consent.id.desc())
        .first()
    )
    if existing and existing.status == "granted":
        return {"msg": "已授权，无需重复操作", "teacher_username": form.teacher_username, "status": "granted"}
    consent = Consent(
        student_username=form.student_username,
        teacher_username=form.teacher_username,
        status="granted",
        revoked_at=None,
    )
    db.add(consent)
    db.commit()
    return {"msg": "授权成功，老师现在可以查看你共享的内容", "teacher_username": form.teacher_username, "status": "granted"}


# 5.3 学生撤回授权，撤回后相关访问立即失效
@router.delete("/consent")
def revoke_consent(
    student_username: str = Query(...),
    teacher_username: str = Query(...),
    db: Session = Depends(get_db),
):
    consent = (
        db.query(Consent)
        .filter(
            Consent.student_username == student_username,
            Consent.teacher_username == teacher_username,
        )
        .order_by(Consent.id.desc())
        .first()
    )
    if not consent or consent.status != "granted":
        raise HTTPException(status_code=400, detail="当前没有生效中的授权")
    consent.status = "revoked"
    consent.revoked_at = datetime.utcnow()
    db.commit()
    return {"msg": "已撤回授权，老师将无法再查看你的内容", "teacher_username": teacher_username, "status": "revoked"}


# 5.3 老师查看已授权的学生列表（只能看到授权过的）
@router.get("/teacher/{teacher_username}/students")
def list_authorized_students(teacher_username: str, db: Session = Depends(get_db)):
    rows = (
        db.query(Consent)
        .filter(Consent.teacher_username == teacher_username, Consent.status == "granted")
        .all()
    )
    students = sorted({r.student_username for r in rows})
    return {
        "msg": "查询成功",
        "teacher_username": teacher_username,
        "count": len(students),
        "data": students,
    }


# 5.3 老师查看某个学生的行动摘要，未授权则拒绝
@router.get("/teacher/{teacher_username}/student/{student_username}")
def view_student_summary(teacher_username: str, student_username: str, db: Session = Depends(get_db)):
    if not has_consent(db, student_username, teacher_username):
        raise HTTPException(status_code=403, detail="未获得该学生授权，无法查看")
    sessions = (
        db.query(ActionSession)
        .filter(ActionSession.username == student_username)
        .order_by(ActionSession.id.desc())
        .limit(20)
        .all()
    )
    return {
        "msg": "查询成功",
        "student_username": student_username,
        "teacher_username": teacher_username,
        "count": len(sessions),
        "data": [session_summary(s) for s in sessions],
    }


class FollowUpForm(BaseModel):
    status: str  # 待查看 / 已查看 / 已处理
    teacher_note: Optional[str] = None
    teacher_username: str


# 5.3 老师跟进 / 更新求助请求状态，需拥有该学生授权
@router.patch("/teacher/requests/{request_id}")
def follow_up_request(
    request_id: int,
    form: FollowUpForm,
    db: Session = Depends(get_db),
):
    if form.status not in ("待查看", "已查看", "已处理"):
        raise HTTPException(status_code=400, detail="状态值无效")
    req = db.query(SupportRequest).filter(SupportRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="求助请求不存在")
    if not has_consent(db, req.student_username, form.teacher_username):
        raise HTTPException(status_code=403, detail="未获得该学生授权，无法跟进")
    req.status = form.status
    if form.teacher_note is not None:
        req.teacher_note = form.teacher_note
    req.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(req)
    return {"msg": "已更新", "data": request_to_dict(req)}


# ===== #8 老师端预警信息：由学生的行动反馈 / 求助情况自动生成 =====

WARNING_TYPE_LEVELS = {
    "求助未处理": "高",
    "连续反馈更累": "高",
    "多次反馈更累": "中",
    "多次跳过行动": "中",
}


def warning_to_dict(w: Warning) -> dict:
    return {
        "id": w.id,
        "student_username": w.student_username,
        "warning_type": w.warning_type,
        "reason": w.reason,
        "level": w.level,
        "status": w.status,
        "teacher_note": w.teacher_note,
        "created_at": w.created_at.isoformat() if w.created_at else None,
        "updated_at": w.updated_at.isoformat() if w.updated_at else None,
    }


def authorized_students(db: Session, teacher_username: str) -> set:
    rows = (
        db.query(Consent)
        .filter(Consent.teacher_username == teacher_username, Consent.status == "granted")
        .all()
    )
    return {r.student_username for r in rows}


def scan_student_warnings(db: Session, student_username: str) -> int:
    """扫描单个学生并生成新的待关注预警；同类型已有待关注则不重复生成。返回新增条数。"""
    candidates = []

    open_reqs = (
        db.query(SupportRequest)
        .filter(SupportRequest.student_username == student_username, SupportRequest.status == "待查看")
        .count()
    )
    if open_reqs > 0:
        candidates.append(("求助未处理", f"该学生有 {open_reqs} 条待处理的求助请求"))

    recent = (
        db.query(ActionSession)
        .filter(ActionSession.username == student_username)
        .order_by(ActionSession.id.desc())
        .limit(3)
        .all()
    )
    fb = [s for s in recent if s.feedback]
    tired = [s for s in fb if s.feedback == "更累"]
    if len(fb) >= 2 and len(tired) == len(fb):
        candidates.append(("连续反馈更累", f"最近 {len(tired)} 次行动反馈均为'更累'"))
    elif len(tired) >= 2:
        candidates.append(("多次反馈更累", f"最近 {len(fb)} 次行动中有 {len(tired)} 次反馈'更累'"))

    if len(recent) >= 3 and all(s.status == "skipped" for s in recent):
        candidates.append(("多次跳过行动", f"最近 {len(recent)} 次行动全部被跳过"))

    added = 0
    for wtype, reason in candidates:
        existing = (
            db.query(Warning)
            .filter(
                Warning.student_username == student_username,
                Warning.warning_type == wtype,
            )
            .order_by(Warning.id.desc())
            .first()
        )
        if existing and existing.status == "待关注":
            continue  # 仍有开放中的同类型预警，不重复生成
        if existing:
            # 已关注但触发条件依然成立：重新开放原预警，避免累计重复记录
            existing.status = "待关注"
            existing.reason = reason
            existing.updated_at = datetime.utcnow()
        else:
            db.add(Warning(
                student_username=student_username,
                warning_type=wtype,
                reason=reason,
                level=WARNING_TYPE_LEVELS[wtype],
                status="待关注",
            ))
        added += 1
    db.commit()
    return added


@router.post("/teacher/{teacher_username}/warnings/scan")
def scan_warnings(
    teacher_username: str,
    student_username: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    if student_username:
        if not has_consent(db, student_username, teacher_username):
            raise HTTPException(status_code=403, detail="未获得该学生授权，无法扫描")
        targets = [student_username]
    else:
        targets = sorted(authorized_students(db, teacher_username))
    total = 0
    for s in targets:
        total += scan_student_warnings(db, s)
    return {"msg": "扫描完成", "scanned": len(targets), "new_warnings": total}


@router.get("/teacher/{teacher_username}/warnings")
def list_warnings(
    teacher_username: str,
    status: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    students = authorized_students(db, teacher_username)
    q = db.query(Warning).filter(Warning.student_username.in_(students))
    if status:
        q = q.filter(Warning.status == status)
    if level:
        q = q.filter(Warning.level == level)
    ws = q.order_by(Warning.id.desc()).all()
    return {
        "msg": "查询成功",
        "teacher_username": teacher_username,
        "count": len(ws),
        "data": [warning_to_dict(w) for w in ws],
    }


class AckWarningForm(BaseModel):
    teacher_username: str
    status: str = "已关注"
    teacher_note: Optional[str] = None


@router.patch("/warnings/{warning_id}")
def acknowledge_warning(warning_id: int, form: AckWarningForm, db: Session = Depends(get_db)):
    if form.status not in ("待关注", "已关注"):
        raise HTTPException(status_code=400, detail="状态值无效")
    w = db.query(Warning).filter(Warning.id == warning_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="预警不存在")
    if not has_consent(db, w.student_username, form.teacher_username):
        raise HTTPException(status_code=403, detail="未获得该学生授权，无法处理该预警")
    w.status = form.status
    if form.teacher_note is not None:
        w.teacher_note = form.teacher_note
    w.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(w)
    return {"msg": "已更新", "data": warning_to_dict(w)}


# ===== #17 老师端查看学生身体数据与心理感受关联（需学生授权）=====
@router.get("/teacher/{teacher_username}/correlation/{student_username}")
def view_student_correlation(
    teacher_username: str,
    student_username: str,
    db: Session = Depends(get_db),
):
    if not has_consent(db, student_username, teacher_username):
        raise HTTPException(status_code=403, detail="未获得该学生授权，无法查看")
    return {
        "msg": "查询成功",
        "student_username": student_username,
        "teacher_username": teacher_username,
        "data": compute_correlation(db, student_username),
    }