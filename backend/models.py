from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from database import Base

class MatchRecord(Base):
    __tablename__ = "match_records"

    id = Column(Integer, primary_key=True, index=True)
    
    # 分析类型标识：single-单岗位分析, batch_item-深度匹配项
    analysis_type = Column(String(20), nullable=True, default='single', comment='分析类型')

    # ---------- 单岗位分析字段（兼容原有数据） ----------
    job_title = Column(Text, nullable=True, comment='用户输入的目标岗位名称')
    job_description = Column(Text, nullable=True, comment='用户输入的岗位描述')
    resume_text = Column(Text, nullable=True, comment='解析出的简历文本')
    match_score = Column(Integer, nullable=True, comment='匹配分数')
    core_strengths = Column(Text, nullable=True, comment='核心亮点(JSON数组)')
    missing_skills = Column(Text, nullable=True, comment='缺失技能(JSON数组)')
    optimization_suggestions = Column(Text, nullable=True, comment='优化建议(JSON对象数组)')
    recommended_position = Column(Text, nullable=True, comment='推荐的岗位名称（单岗位分析）')
    project_methods = Column(Text, nullable=True, comment='项目实践经验的方法(JSON数组)')
    project_suggestions = Column(Text, nullable=True, comment='推荐提升项目(JSON数组)')

    # ---------- 深度匹配特有字段 ----------
    matched_requirements = Column(Text, nullable=True, comment='匹配项列表(JSON数组)')
    unmatched_requirements = Column(Text, nullable=True, comment='未匹配项列表(JSON数组)')
    conclusion = Column(Text, nullable=True, comment='结论')

    # ---------- 岗位基本信息（深度匹配时使用） ----------
    job_name = Column(Text, nullable=True, comment='岗位名称')
    company = Column(Text, nullable=True, comment='公司名称')
    url = Column(Text, nullable=True, comment='岗位链接')
    location = Column(Text, nullable=True, comment='工作地点')
    salary = Column(Text, nullable=True, comment='薪资')
    similarity_score = Column(Text, nullable=True, comment='向量相似度')

    created_at = Column(TIMESTAMP, server_default=func.now(), comment='创建时间')