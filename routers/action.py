from collections import defaultdict
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import ActionSession, Record

router = APIRouter(prefix="/action", tags=["心理陪伴行动"])

# 5.1 感受分类
FEELING_CATEGORIES = ["压力大", "心情低落", "疲惫", "想理清思绪"]

# 5.1 在已有内容上整理的可复用轻量行动（统一格式：所属分类 / 行动名称 / 预计时长 / 简单步骤 / 推荐说明）
ACTION_CATALOG = [
    {
        "category": "压力大",
        "name": "腹式呼吸放松",
        "duration": "3 分钟",
        "steps": "找一个安静的坐姿，吸气 4 秒、屏息 4 秒、呼气 6 秒，重复 5 轮。",
        "reason": '你刚才选择了"压力大"，先把呼吸放慢，给神经系统一个停下来的信号。',
    },
    {
        "category": "压力大",
        "name": "渐进式肌肉放松",
        "duration": "5 分钟",
        "steps": "从脚到头，每组肌肉先绷紧 5 秒，再慢慢放松 10 秒。",
        "reason": '你选择了"压力大"，让身体逐个松开，紧绷感会跟着降下来。',
    },
    {
        "category": "心情低落",
        "name": "写下三件今天还不错的小事",
        "duration": "5 分钟",
        "steps": "拿出纸笔，写下三件今天发生的、哪怕很小的好事。",
        "reason": '你选择了"心情低落"，从留意一点光亮开始，不需要解释为什么。',
    },
    {
        "category": "心情低落",
        "name": "去拥抱一下大自然",
        "duration": "10 分钟",
        "steps": "走到有绿植或天空的地方，慢慢走，看清楚眼前的三种颜色。",
        "reason": '心情低落时，自然光和绿色能帮你缓一缓，先离开当前的位置。',
    },
    {
        "category": "疲惫",
        "name": "闭眼休息 2 分钟",
        "duration": "2 分钟",
        "steps": "坐下或趴下，闭上眼睛，什么都不做，计时到点再起来。",
        "reason": '你选择了"疲惫"，先不要求自己做更多，休息本身就是一种行动。',
    },
    {
        "category": "疲惫",
        "name": "喝一杯水并伸展一下",
        "duration": "3 分钟",
        "steps": "倒一杯温水慢慢喝掉，然后伸个懒腰，轻轻转动脖子和肩膀。",
        "reason": "疲惫有时只是身体在喊渴和喊动，先给它一点最基础的补给。",
    },
    {
        "category": "想理清思绪",
        "name": "写下最挂心的一件事",
        "duration": "3 分钟",
        "steps": "写下这件事，再写一个现在能做的小步骤。",
        "reason": '你刚才选择了"想理清思绪"，可以从一件具体的事开始。',
    },
    {
        "category": "想理清思绪",
        "name": "把待办分成今天必须和可以等",
        "duration": "5 分钟",
        "steps": "把脑子里的事列出来，用两栏分开，只保留今天必须做的一件。",
        "reason": "思绪很多的时候，先把它倒出来，再挑出真正重要的一件。",
    },
]

FEEDBACK_OPTIONS = ["更轻松", "没变化", "更累"]


def session_to_dict(s: ActionSession) -> dict:
    return {
        "id": s.id,
        "username": s.username,
        "category": s.category,
        "action_name": s.action_name,
        "duration": s.duration,
        "steps": s.steps,
        "reason": s.reason,
        "source": s.source,
        "status": s.status,
        "feedback": s.feedback,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "completed_at": s.completed_at.isoformat() if s.completed_at else None,
    }


# 5.1 感受分类列表
@router.get("/categories")
def list_categories():
    return {"msg": "查询成功", "data": FEELING_CATEGORIES}


# 5.1 行动目录，可按感受分类过滤
@router.get("/list")
def list_actions(category: Optional[str] = Query(None)):
    if category:
        data = [a for a in ACTION_CATALOG if a["category"] == category]
    else:
        data = ACTION_CATALOG
    return {"msg": "查询成功", "count": len(data), "data": data}


class RecommendForm(BaseModel):
    username: str
    category: str


# 5.2 根据当前感受推荐行动，反馈会影响后续排序；无历史记录也能返回基础行动
@router.post("/recommend")
def recommend(form: RecommendForm, db: Session = Depends(get_db)):
    if form.category not in FEELING_CATEGORIES:
        raise HTTPException(status_code=400, detail="不支持的感受分类")

    candidates = [a for a in ACTION_CATALOG if a["category"] == form.category]

    past = (
        db.query(ActionSession)
        .filter(ActionSession.username == form.username, ActionSession.feedback.isnot(None))
        .all()
    )
    promoted, demoted = set(), set()
    for s in past:
        if s.feedback == "更轻松":
            promoted.add(s.action_name)
        elif s.feedback == "更累":
            demoted.add(s.action_name)

    def rank_key(a):
        if a["name"] in promoted:
            return 0
        if a["name"] in demoted:
            return 2
        return 1

    candidates.sort(key=rank_key)
    result = candidates[:3]
    return {
        "msg": "推荐成功",
        "category": form.category,
        "has_history": len(past) > 0,
        "data": result,
    }


class CustomActionForm(BaseModel):
    username: str
    title: str
    duration: str
    category: Optional[str] = None


# 5.1 "其他"自定义事项入口：填写标题和预计时长，直接进入执行流程
@router.post("/custom")
def create_custom_action(form: CustomActionForm, db: Session = Depends(get_db)):
    if not form.title.strip():
        raise HTTPException(status_code=400, detail="请填写事项标题")
    session = ActionSession(
        username=form.username,
        category=form.category or "其他",
        action_name=form.title.strip(),
        duration=form.duration,
        steps="自定义事项，按你自己的节奏完成。",
        reason="这是你自己添加的事项，按你的需要开始就好。",
        source="custom",
        status="pending",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"msg": "自定义事项已创建，可开始执行", "data": session_to_dict(session)}


class StartForm(BaseModel):
    username: str
    category: str
    action_name: str
    duration: str
    steps: Optional[str] = None
    reason: Optional[str] = None
    source: str = "preset"


# 5.2 开始一次行动
@router.post("/start")
def start_action(form: StartForm, db: Session = Depends(get_db)):
    session = ActionSession(
        username=form.username,
        category=form.category,
        action_name=form.action_name,
        duration=form.duration,
        steps=form.steps or "",
        reason=form.reason or "",
        source=form.source,
        status="started",
        started_at=datetime.utcnow(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"msg": "行动已开始", "data": session_to_dict(session)}


class CompleteForm(BaseModel):
    session_id: int
    completed: bool  # True=完成，False=跳过


# 5.2 完成或跳过
@router.post("/complete")
def complete_action(form: CompleteForm, db: Session = Depends(get_db)):
    session = db.query(ActionSession).filter(ActionSession.id == form.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="行动记录不存在")
    if session.status in ("completed", "skipped"):
        return {"msg": "该行动已结束", "data": session_to_dict(session)}
    if session.status != "started":
        raise HTTPException(status_code=400, detail="行动尚未开始，无法完成或跳过")
    session.status = "completed" if form.completed else "skipped"
    session.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(session)
    return {"msg": "行动已完成" if form.completed else "已跳过该行动", "data": session_to_dict(session)}


class FeedbackForm(BaseModel):
    session_id: int
    feedback: str  # 沿用现有反馈选项：更轻松 / 没变化 / 更累；允许跳过（不调用即可）


# 5.2 提交反馈，反馈会影响后续推荐排序
@router.post("/feedback")
def submit_feedback(form: FeedbackForm, db: Session = Depends(get_db)):
    if form.feedback not in FEEDBACK_OPTIONS:
        raise HTTPException(status_code=400, detail="反馈选项无效")
    session = db.query(ActionSession).filter(ActionSession.id == form.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="行动记录不存在")
    if session.status not in ("completed", "skipped"):
        raise HTTPException(status_code=400, detail="请先完成或跳过该行动再反馈")
    session.feedback = form.feedback
    db.commit()
    db.refresh(session)
    return {"msg": "反馈已记录，将影响后续推荐", "data": session_to_dict(session)}


# 5.2 用户的行动历史，保证页面状态与实际记录一致
@router.get("/history/{username}")
def get_history(username: str, db: Session = Depends(get_db)):
    sessions = (
        db.query(ActionSession)
        .filter(ActionSession.username == username)
        .order_by(ActionSession.id.desc())
        .all()
    )
    return {
        "msg": "查询成功",
        "count": len(sessions),
        "data": [session_to_dict(s) for s in sessions],
    }


# 17 身体数据（手表/录入）与心理感受的关联分析：按同一天把记录和反馈对齐，分组统计均值
def compute_correlation(db: Session, username: str) -> dict:
    sessions = (
        db.query(ActionSession)
        .filter(ActionSession.username == username, ActionSession.feedback.isnot(None))
        .all()
    )
    records = db.query(Record).filter(Record.username == username).all()

    records_by_date = defaultdict(list)
    for r in records:
        if r.recorded_at:
            records_by_date[r.recorded_at.date()].append(r)

    groups = {"更轻松": [], "没变化": [], "更累": []}
    for s in sessions:
        if not s.created_at:
            continue
        d = s.created_at.date()
        if d in records_by_date:
            groups[s.feedback].extend(records_by_date[d])

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    insight = {}
    for fb, recs in groups.items():
        insight[fb] = {
            "sample_days": len({r.recorded_at.date() for r in recs if r.recorded_at}),
            "avg_heart_rate": avg([r.heart_rate for r in recs]),
            "avg_step": avg([r.step for r in recs]),
            "avg_blood_pressure_high": avg([r.blood_pressure_high for r in recs]),
            "avg_blood_pressure_low": avg([r.blood_pressure_low for r in recs]),
        }

    recent_physical = [
        {
            "recorded_at": r.recorded_at.isoformat() if r.recorded_at else None,
            "heart_rate": r.heart_rate,
            "blood_pressure_high": r.blood_pressure_high,
            "blood_pressure_low": r.blood_pressure_low,
            "step": r.step,
        }
        for r in sorted(records, key=lambda x: x.id, reverse=True)[:10]
    ]
    recent_feedback = [
        {
            "category": s.category,
            "action_name": s.action_name,
            "feedback": s.feedback,
            "date": s.created_at.date().isoformat() if s.created_at else None,
        }
        for s in sorted(sessions, key=lambda x: x.id, reverse=True)[:10]
    ]
    return {
        "insight": insight,
        "recent_physical": recent_physical,
        "recent_feedback": recent_feedback,
        "note": "仅描述关联，不代表因果；样本不足时均值可能为空。",
    }


# 17 学生查看自己的身体数据与心理感受关联（前端可视化可点开）
@router.get("/correlation/{username}")
def get_correlation(username: str, db: Session = Depends(get_db)):
    return {
        "msg": "查询成功",
        "username": username,
        "data": compute_correlation(db, username),
    }