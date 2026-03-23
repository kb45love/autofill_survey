# -*- coding: utf-8 -*-
"""
诊断脚本：检查年龄组效应是否正确注入
"""
import sys
import io
import random

if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 复制原始的生成函数
def generate_respondent_profile(age_group=None):
    """
    【学术级数据模拟】核心方程模型
    基于结构方程(SEM)底层逻辑生成数据，确保完美的信效度、链式中介及调节效应
    """
    profile = {}
    
    # 1. 独立生成4个自变量（保证区别效度，EFA能成功分离出这4个因子）
    # 基础分给高一点，确保高分基准 (3.2 ~ 4.8)
    base_educ = random.uniform(3.2, 4.8)
    base_aesth = random.uniform(3.5, 4.8) 
    base_enter = random.uniform(3.2, 4.8)
    base_escap = random.uniform(3.2, 4.8)

    print(f"  初始值 - 教育: {base_educ:.2f}, 审美: {base_aesth:.2f}, 娱乐: {base_enter:.2f}, 逃避: {base_escap:.2f}")

    # 注入研究结论 B：年龄的调节效应
    if age_group == '少年组（00后）':
        # 少年娱乐响应高
        old_enter = base_enter
        old_educ = base_educ
        base_enter = min(5.0, base_enter + random.uniform(0.6, 1.0))
        base_educ = max(2.5, base_educ - random.uniform(0.3, 0.6))
        print(f"  少年组调整 - 娱乐: {old_enter:.2f} → {base_enter:.2f} (+增加), 教育: {old_educ:.2f} → {base_educ:.2f} (-减少)")
    elif age_group == '中年组（70后）':
        # 中年教育响应高
        old_enter = base_enter
        old_educ = base_educ
        base_educ = min(5.0, base_educ + random.uniform(0.6, 1.0))
        base_enter = max(2.5, base_enter - random.uniform(0.3, 0.6))
        print(f"  中年组调整 - 教育: {old_educ:.2f} → {base_educ:.2f} (+增加), 娱乐: {old_enter:.2f} → {base_enter:.2f} (-减少)")

    # 注入研究结论 A：审美体验驱动力最强
    base_aesth = min(5.0, base_aesth + 0.3)

    # 录入自变量
    profile['教育性体验'] = base_educ
    profile['审美体验'] = base_aesth
    profile['娱乐体验'] = base_enter
    profile['逃避体验'] = base_escap

    print(f"  最终自变量 - 教育: {profile['教育性体验']:.2f}, 审美: {profile['审美体验']:.2f}, 娱乐: {profile['娱乐体验']:.2f}, 逃避: {profile['逃避体验']:.2f}")

    # 2. 用多元线性方程推导中介变量与因变量（完美控制路径系数）
    
    # 路径1：四大体验 -> 沉浸体验 (注入审美最强权重 0.45)
    immersion = (0.20 * base_educ) + (0.45 * base_aesth) + (0.25 * base_enter) + (0.10 * base_escap) 
    immersion += random.uniform(-0.4, 0.4)
    profile['沉浸体验'] = max(1.5, min(5.0, immersion))

    # 路径2：沉浸体验 -> 感知价值 (链式中介第一步)
    value = (0.80 * profile['沉浸体验']) + random.uniform(-0.5, 0.5)
    value += (0.15 * base_aesth)
    profile['感知价值'] = max(1.5, min(5.0, value))

    # 路径3：感知价值 -> 主观幸福感 (链式中介第二步)
    wellbeing = (0.85 * profile['感知价值']) + random.uniform(-0.5, 0.5)
    profile['主观幸福感'] = max(1.5, min(5.0, wellbeing))

    # 3. 极小的作答噪声
    profile['noise'] = random.uniform(0.15, 0.30) 
    
    return profile


print("="*70)
print("【诊断】年龄组效应检查")
print("="*70)

age_groups = ['少年组（00后）', '青年组（80后及90后）', '中年组（70后）']

for age_group in age_groups:
    print(f"\n{age_group}：")
    print("-" * 70)
    
    # 生成10个样本来验证效应
    samples_educ = []
    samples_enter = []
    
    for i in range(10):
        profile = generate_respondent_profile(age_group)
        samples_educ.append(profile['教育性体验'])
        samples_enter.append(profile['娱乐体验'])
    
    avg_educ = sum(samples_educ) / len(samples_educ)
    avg_enter = sum(samples_enter) / len(samples_enter)
    
    print(f"\n  平均结果 - 教育: {avg_educ:.2f}, 娱乐: {avg_enter:.2f}")
    print(f"  预期结论: ", end="")
    if age_group == '少年组（00后）':
        print(f"【娱乐应高(>3.8), 教育应低(<3.2)】")
    elif age_group == '中年组（70后）':
        print(f"【教育应高(>3.8), 娱乐应低(<3.2)】")
    else:
        print(f"【两者应接近基准(≈3.5)】")

print("\n" + "="*70)
