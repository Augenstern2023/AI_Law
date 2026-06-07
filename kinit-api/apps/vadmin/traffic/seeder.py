# -*- coding: utf-8 -*-
# @time: 2026-05-10
# @desc: 交通事故法律咨询模块——数据库初始律师数据填充脚本

import asyncio
import os
import sys

# 1. 自动挂载项目根目录，防止出现模块导入(ImportError)错误
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from sqlalchemy.future import select
from core.database import session_factory  # 引入 Kinit 真实的异步 Session 构造器
from apps.vadmin.traffic.models.traffic import VadminLawyer
from apps.vadmin.auth.models.user import VadminUser
# ==================== 4名真实专家律师数据定义 ====================
MOCK_LAWYERS = [
    {
        "name": "张伟",
        "avatar": "https://k-typora.oss-cn-beijing.aliyuncs.com/kinit/logo.png",
        "title": "高级合伙人",
        "experience_years": 15,
        "areas": "交通事故,保险理赔,伤残鉴定",
        "tags": ["15年经验", "办案3200+", "高胜率92%"],
        "score": 4.9,
        "case_count": 3200,
        "success_rate": 92,
        "bio": "张伟律师专攻重大交通事故人身损害赔偿诉讼，经验极其丰富，办案风格沉稳果断。",
        "consult_fee": 200.00,
        "is_active": True
    },
    {
        "name": "李敏",
        "avatar": "https://k-typora.oss-cn-beijing.aliyuncs.com/kinit/logo.png",
        "title": "资深执业律师",
        "experience_years": 10,
        "areas": "保险理赔,合同纠纷,交强险纠纷",
        "tags": ["10年经验", "保险精通", "调解专家"],
        "score": 4.8,
        "case_count": 1800,
        "success_rate": 89,
        "bio": "李敏律师执业十年来，专注于车辆折损评估与商业三者险理赔穿透，精通合同纠纷调解。",
        "consult_fee": 150.00,
        "is_active": True
    },
    {
        "name": "王强",
        "avatar": "https://k-typora.oss-cn-beijing.aliyuncs.com/kinit/logo.png",
        "title": "资深执业律师",
        "experience_years": 12,
        "areas": "伤残鉴定,人身损害,医疗纠纷",
        "tags": ["12年经验", "法医背景", "伤残理赔"],
        "score": 4.9,
        "case_count": 2400,
        "success_rate": 91,
        "bio": "王强律师拥有医学背景，擅长处理事故致残级别鉴定纠纷与后续医疗费赔偿评估。",
        "consult_fee": 180.00,
        "is_active": True
    },
    {
        "name": "陈静",
        "avatar": "https://k-typora.oss-cn-beijing.aliyuncs.com/kinit/logo.png",
        "title": "骨干执业律师",
        "experience_years": 8,
        "areas": "民事诉讼,交通事故,执行代理",
        "tags": ["8年经验", "执行高效", "诉讼能手"],
        "score": 4.7,
        "case_count": 1200,
        "success_rate": 87,
        "bio": "陈静律师主打民商事执行代理程序，专注破解“赢了官司拿不到执行款”的强制执行死穴。",
        "consult_fee": 120.00,
        "is_active": True
    }
]


async def seed_data():
    print("⏳ 正在通过 session_factory 连接数据库...")
    async with session_factory() as db:
        # 1. 检查是否已经存在律师，防止重复导入
        stmt = select(VadminLawyer)
        result = await db.execute(stmt)
        existing_lawyers = result.scalars().all()

        if len(existing_lawyers) > 0:
            print("⚠️ 数据库中已存在律师数据，已自动跳过初始化，防止数据污染。")
            return

        print("📝 开始写入 4 名专家律师的种子初始化数据...")
        # 2. 循环添加律师
        for item in MOCK_LAWYERS:
            lawyer = VadminLawyer(
                name=item["name"],
                avatar=item["avatar"],
                title=item["title"],
                experience_years=item["experience_years"],
                areas=item["areas"],
                tags=item["tags"],
                score=item["score"],
                case_count=item["case_count"],
                success_rate=item["success_rate"],
                bio=item["bio"],
                consult_fee=item["consult_fee"],
                is_active=item["is_active"]
            )
            db.add(lawyer)

        # 3. 提交事务
        await db.commit()
        print("✅ 恭喜！专家律师初始化数据已全部成功灌入数据库！")


if __name__ == "__main__":
    asyncio.run(seed_data())