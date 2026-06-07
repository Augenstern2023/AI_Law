# -*- coding: utf-8 -*-
# @time: 2026-05-10
# @desc: 交通事故AI全链路集成测试脚本（自诊断与高容错版）

import requests
import time
import sys
import traceback  # 引入堆栈追踪，精准定位崩溃行

# ==================== 自动化测试基础配置 ====================
BASE_URL = "http://127.0.0.1:9000/api/v1"
TEST_PHONE = "15020221010"
TEST_PASSWORD = "kinit2022"


class TrafficSystemTester:

    def __init__(self):
        self.headers = {"Content-Type": "application/json"}
        self.token = None
        self.case_id = None

    def print_step(self, title: str):
        print("\n" + "=" * 60)
        print(f"👉 [测试步骤]: {title}")
        print("=" * 60)

    def run_all_tests(self):
        try:
            # 1. 登录鉴权测试
            if not self.test_login():
                print("❌ 核心登录测试失败，测试终止。")
                return

            # 2. 获取律师列表测试
            self.test_get_lawyers()

            # 3. 提报事故案件测试
            if not self.test_submit_case():
                print("❌ 提报案件测试失败，无法进行后续AI轮询。")
                return

            # 4. 轮询 AI 分析报告状态
            if not self.test_poll_ai_report():
                print("❌ AI 研判超时或解析失败。")
                return

            # 5. 起草法律文书测试
            self.test_generate_document()

            print("\n" + "★" * 60)
            print("🎉 恭喜！全链路接口自动化测试全部成功通过！")
            print("★" * 60)

        except Exception as e:
            print("\n❌ [测试执行中发生非正常中断崩溃！]")
            print("-" * 60)
            # 【核心功能】：打印极其详尽的报错堆栈，包含出错的具体行号
            traceback.print_exc()
            print("-" * 60)
            print("💡 提示：请查看上方 Traceback，找到最下方的本脚本行号，即可知晓是哪个接口数据结构不符。")

    def test_login(self) -> bool:
        self.print_step("1. 模拟移动端进行手机号+密码登录鉴权")
        login_url = f"{BASE_URL}/auth/login/phone"
        payload = {
            "telephone": TEST_PHONE,
            "password": TEST_PASSWORD
        }

        response = requests.post(login_url, json=payload, headers=self.headers)
        if response.status_code == 200:
            res_json = response.json()
            print(f"  [DEBUG] 登录返回数据: {res_json}")

            # 【高容错解析】：适配 Kinit 不同的 Token 嵌套格式
            data = res_json.get("data", {})
            if isinstance(data, dict):
                self.token = data.get("access_token")
            elif isinstance(data, list) and len(data) > 0:
                self.token = data[0].get("access_token") if isinstance(data[0], dict) else None
            else:
                self.token = res_json.get("access_token")  # 适配无 data 扁平化返回

            if self.token:
                self.headers["Authorization"] = f"Bearer {self.token}"
                print("✅ 登录成功！")
                print(f"  - 令牌Token摘要: Bearer {self.token[:20]}...")
                return True

        print(f"❌ 登录失败！HTTP状态码: {response.status_code} | 响应: {response.text}")
        return False

    def test_get_lawyers(self):
        self.print_step("2. 获取金牌专家律师团队列表")
        url = f"{BASE_URL}/traffic/lawyer"

        response = requests.get(url, headers=self.headers)
        assert response.status_code == 200, "获取律师接口应返回 200"

        res_json = response.json()
        print(f"  [DEBUG] 获取律师返回数据: {res_json}")

        # 兼容处理 data 字段为列表
        lawyers = res_json.get("data", [])
        if not isinstance(lawyers, list):
            lawyers = []

        print(f"✅ 成功加载出 {len(lawyers)} 名在售专家律师！")
        for idx, lawyer in enumerate(lawyers, 1):
            if isinstance(lawyer, dict):
                print(
                    f"  - 律师 {idx}: 【{lawyer.get('name')}】 | 职称: {lawyer.get('title')} | 咨询费: ¥{lawyer.get('consult_fee')}/半小时")

    def test_submit_case(self) -> bool:
        self.print_step("3. 模拟事故信息提交（触发AI异步分析）")
        url = f"{BASE_URL}/traffic/accident/case/submit"

        payload = {
            "images": ["https://k-typora.oss-cn-beijing.aliyuncs.com/kinit/logo.png"],
            "accident_time": "2026-05-10 14:30:00",
            "accident_location": "北京市朝阳区建国路万达广场十字路口",
            "accident_type": "追尾碰撞",
            "user_role": "甲方驾驶员(我方)",
            "has_injury": "仅轻微伤/擦伤",
            "duty_type": "对方全责(未保持安全距离)",
            "description": "我开着一辆奥迪正在等红灯，后方一辆五菱宏光追尾了我，对方全责。导致我的后备箱变形。我颈部受到震荡挫伤，医生建议误工7天。",
            "insurance_info": "我方投保了平安险"
        }

        response = requests.post(url, json=payload, headers=self.headers)
        if response.status_code == 200:
            res_json = response.json()
            print(f"  [DEBUG] 提交案件返回数据: {res_json}")

            data = res_json.get("data", {})
            if isinstance(data, list) and len(data) > 0:
                data = data[0]

            if isinstance(data, dict):
                self.case_id = data.get("case_id")
                print("✅ 案件提报成功！后端已秒级返回。")
                print(f"  - 分配案件ID: {self.case_id}")
                print(f"  - 初始分析状态: {data.get('status')}")
                return True

        print(f"❌ 提报失败！状态码: {response.status_code} | 响应: {response.text}")
        return False

    def test_poll_ai_report(self) -> bool:
        self.print_step("4. 自动高频轮询大模型 AI 研判进度")
        url = f"{BASE_URL}/traffic/accident/case/status/{self.case_id}"

        max_retries = 15
        interval = 3

        print("⏳ 开启每3秒一次的AI报告状态拉取...")
        for i in range(1, max_retries + 1):
            response = requests.get(url, headers=self.headers)
            if response.status_code != 200:
                print(f"❌ 轮询异常终止，HTTP状态码: {response.status_code}")
                return False

            res_json = response.json()
            data = res_json.get("data", {})
            if isinstance(data, list) and len(data) > 0:
                data = data[0]

            if isinstance(data, dict):
                status = data.get("status")
                print(f"  [第 {i} 次轮询] - 当前AI生成状态: 【{status}】")

                if status == "completed":
                    print("\n✅ AI 异步分析圆满成功！")
                    report = data.get("ai_report", {})
                    print("-" * 60)
                    print(
                        f"⚖️ 判定我方责任比例: {report.get('liability_ratio_self')}% | 对方责任: {report.get('liability_ratio_other')}%")
                    print(f"💰 预估损失赔偿总合计: ¥{report.get('total_amount')}")
                    print("-" * 60)
                    return True
                elif status == "failed":
                    print(f"❌ 大模型内部研判失败。异常详情: {data.get('error_msg')}")
                    return False
            else:
                print(f"❌ 轮询解析异常，data非预期格式: {type(data)}")
                return False

            time.sleep(interval)

        print("❌ 轮询超时！")
        return False

    def test_generate_document(self):
        self.print_step("5. 申请AI一键自动起草法律文书")
        url = f"{BASE_URL}/traffic/legal/document/generate"

        payload = {
            "case_id": self.case_id,
            "doc_type": "settlement",
            "title": "交通事故私下和解协议书",
            "variables": {
                "受害人姓名(甲方)": "张三",
                "肇事人姓名(乙方)": "李四",
                "和解总金额": "2200元"
            }
        }

        response = requests.post(url, json=payload, headers=self.headers)
        assert response.status_code == 200, "生成文书接口应返回 200"

        res_json = response.json()
        print(f"  [DEBUG] 文书生成返回数据: {res_json}")

        data = res_json.get("data", {})
        if isinstance(data, list) and len(data) > 0:
            data = data[0]

        if isinstance(data, dict):
            print("✅ 法律文书正文自动起草生成成功！")
            print(f"  - 文书ID: {data.get('document_id')} | 定价: ¥{data.get('price')}")
            print("\n📜 【生成的和解书预览摘要】：")
            print("..." + data.get("content", "")[:250] + "...\n")


if __name__ == "__main__":
    tester = TrafficSystemTester()
    tester.run_all_tests()