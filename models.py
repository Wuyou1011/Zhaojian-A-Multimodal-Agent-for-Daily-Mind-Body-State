from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    hashed_password = Column(String)


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    heart_rate = Column(Integer)
    blood_pressure_high = Column(Integer)
    blood_pressure_low = Column(Integer)
    step = Column(Integer)
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=True)  # 用于与心理感受按日期关联


class Wearable(Base):
    __tablename__ = "wearables"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    device_sn = Column(String)
    device_type = Column(String)
    is_online = Column(Integer)


class ActionSession(Base):
    """一次轻量行动的执行会话：选择 -> 开始 -> 完成或跳过 -> 反馈。"""

    __tablename__ = "action_sessions"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    category = Column(String)          # 感受分类：压力大 / 心情低落 / 疲惫 / 想理清思绪
    action_name = Column(String)       # 行动名称
    duration = Column(String)          # 预计时长，如 "3 分钟"
    steps = Column(Text)               # 简单步骤
    reason = Column(Text)              # 推荐说明
    source = Column(String, default="preset")  # preset / custom
    status = Column(String, default="pending")  # pending / started / completed / skipped
    feedback = Column(String, nullable=True)    # 更轻松 / 没变化 / 更累，允许跳过
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)


class SupportRequest(Base):
    """学生主动提交的心理支持/求助请求。"""

    __tablename__ = "support_requests"

    id = Column(Integer, primary_key=True, index=True)
    student_username = Column(String, index=True)
    content = Column(Text)
    status = Column(String, default="待查看")  # 待查看 / 已查看 / 已处理
    teacher_note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Consent(Base):
    """学生对老师的查看授权。撤回后相关访问立即失效。"""

    __tablename__ = "consents"

    id = Column(Integer, primary_key=True, index=True)
    student_username = Column(String, index=True)
    teacher_username = Column(String, index=True)
    status = Column(String, default="granted")  # granted / revoked
    created_at = Column(DateTime, default=datetime.utcnow)
    revoked_at = Column(DateTime, nullable=True)


class Warning(Base):
    """老师端预警信息：由学生的行动反馈/求助情况自动生成，老师可关注处理。"""

    __tablename__ = "warnings"

    id = Column(Integer, primary_key=True, index=True)
    student_username = Column(String, index=True)
    warning_type = Column(String)    # 求助未处理 / 连续反馈更累 / 多次反馈更累 / 多次跳过行动
    reason = Column(Text)
    level = Column(String)           # 高 / 中 / 低
    status = Column(String, default="待关注")  # 待关注 / 已关注
    teacher_note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)