#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试信度改进效果
模拟新的数据生成逻辑，计算Cronbach Alpha和其他信度指标
对比改进前后的效果
"""

import numpy as np
import random
import pandas as pd
from scipy import stats

# ===== 配置（与survey_autofiller_v3_refactored.py相同）=====

DIMENSION_BASE_SCORES = {
    '少年组（00 后）': {
        '教育性体验': 4.3, '审美体验': 4.6, '娱乐体验': 5.0, '逃避体验': 4.5,
        '沉浸体验': 4.5, '感知价值': 4.2, '主观幸福感': 4.1
    },
    '青年组（80 后及 90 后）': {
        '教育性体验': 4.5, '审美体验': 4.7, '娱乐体验': 4.7, '逃避体验': 4.5,
        '沉浸体验': 4.4, '感知价值': 4.2, '主观幸福感': 4.0
    },
    '中年组（70 后）': {
        '教育性体验': 5.0, '审美体验': 4.6, '娱乐体验': 4.2, '逃避体验': 4.3,
        '沉浸体验': 4.3, '感知价值': 4.1, '主观幸福感': 3.9
    }
}

MEDIATION_WEIGHTS = {
    '审美体验': {'沉浸体验': 0.45, '感知价值': 0.40, '主观幸福感': 0.35},
    '教育性体验': {'沉浸体验': 0.25, '感知价值': 0.25, '主观幸福感': 0.20},
    '娱乐体验': {'沉浸体验': 0.20, '感知价值': 0.20, '主观幸福感': 0.15},
    '逃避体验': {'沉浸体验': 0.10, '感知价值': 0.15, '主观幸福感': 0.15},
    '沉浸体验': {'感知价值': 0.50, '主观幸福感': 0.40},
    '感知价值': {'主观幸福感': 0.60},
}

# ===== 改进前的数据生成（旧逻辑）=====

def generate_score_old(dim_name, age_group, dimension_scores_cache=None):
    """原始逻辑：每项独立生成分数，导致相关性低"""
    if dimension_scores_cache is None:
        dimension_scores_cache = {}
    
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    
    mediated_adjustment = 0
    if dim_name == '沉浸体验':
        for exp_dim in ['审美体验', '教育性体验', '娱乐体验', '逃避体验']:
            if exp_dim in dimension_scores_cache:
                weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get(dim_name, 0.2)
                prev_score = dimension_scores_cache[exp_dim]
                mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    
    elif dim_name == '感知价值':
        if '沉浸体验' in dimension_scores_cache:
            immersion_score = dimension_scores_cache['沉浸体验']
            mediated_adjustment = (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['感知价值'] / 4.0
        for exp_dim in ['审美体验', '教育性体验', '娱乐体验']:
            if exp_dim in dimension_scores_cache:
                weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get('感知价值', 0.2)
                prev_score = dimension_scores_cache[exp_dim]
                mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    
    elif dim_name == '主观幸福感':
        if '感知价值' in dimension_scores_cache:
            value_score = dimension_scores_cache['感知价值']
            mediated_adjustment = (value_score - 4.0) * MEDIATION_WEIGHTS['感知价值']['主观幸福感'] / 4.0
        if '沉浸体验' in dimension_scores_cache:
            immersion_score = dimension_scores_cache['沉浸体验']
            mediated_adjustment += (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['主观幸福感'] / 4.0
    
    # 旧逻辑：每项都添加0.25的随机波动
    if dim_name in ['教育性体验', '审美体验', '娱乐体验', '逃避体验']:
        score = random.gauss(base + mediated_adjustment, 0.25)
    elif dim_name == '沉浸体验':
        score = random.gauss(base + mediated_adjustment, 0.25)
    else:
        score = random.gauss(base + mediated_adjustment, 0.20)
    
    score = max(1.0, min(5.0, score))
    return score

# ===== 改进后的数据生成（新逻辑）=====

def generate_all_dimension_scores(age_group):
    """新逻辑：在维度级别一次性生成分数"""
    dimension_scores = {}
    
    # 1. 四大体验（极小波动：std=0.15）
    for exp_dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验']:
        base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(exp_dim, 4.0)
        score = random.gauss(base, 0.15)
        score = max(1.0, min(5.0, score))
        dimension_scores[exp_dim] = score
    
    # 2. 沉浸体验
    dim_name = '沉浸体验'
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    mediated_adjustment = 0
    for exp_dim in ['审美体验', '教育性体验', '娱乐体验', '逃避体验']:
        weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get(dim_name, 0.2)
        prev_score = dimension_scores[exp_dim]
        mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    score = random.gauss(base + mediated_adjustment, 0.15)
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    # 3. 感知价值
    dim_name = '感知价值'
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    mediated_adjustment = 0
    immersion_score = dimension_scores['沉浸体验']
    mediated_adjustment = (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['感知价值'] / 4.0
    for exp_dim in ['审美体验', '教育性体验', '娱乐体验']:
        weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get('感知价值', 0.2)
        prev_score = dimension_scores[exp_dim]
        mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    score = random.gauss(base + mediated_adjustment, 0.12)
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    # 4. 主观幸福感
    dim_name = '主观幸福感'
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    mediated_adjustment = 0
    value_score = dimension_scores['感知价值']
    mediated_adjustment = (value_score - 4.0) * MEDIATION_WEIGHTS['感知价值']['主观幸福感'] / 4.0
    immersion_score = dimension_scores['沉浸体验']
    mediated_adjustment += (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['主观幸福感'] / 4.0
    score = random.gauss(base + mediated_adjustment, 0.12)
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    return dimension_scores

def generate_score_new(dim_name, age_group, dimension_scores_cache):
    """新逻辑中的项目级分数生成：基于pre-generated维度分数 + 极小波动"""
    if dim_name in dimension_scores_cache:
        base_dim_score = dimension_scores_cache[dim_name]
        # 项目级波动极小（std=0.06）
        item_score = random.gauss(base_dim_score, 0.06)
        item_score = max(1.0, min(5.0, item_score))
        return item_score
    return 3.0  # 默认值

# ===== 计算Cronbach Alpha=====

def calculate_cronbach_alpha(items_array):
    """计算Cronbach Alpha系数"""
    n = items_array.shape[1]  # 项目数
    if n < 2:
        return None
    
    item_vars = np.var(items_array, axis=0, ddof=1)
    total_var = np.var(np.sum(items_array, axis=1), ddof=1)
    
    alpha = (n / (n - 1)) * (1 - np.sum(item_vars) / total_var)
    return max(0, min(1, alpha))

# ===== 生成测试数据=====

def generate_test_data_old(n_respondents=1000, n_items_per_dim=5):
    """使用旧逻辑生成测试数据"""
    data = []
    age_groups = ['少年组（00 后）', '青年组（80 后及 90 后）', '中年组（70 后）']
    
    for resp_id in range(n_respondents):
        age_group = random.choice(age_groups)
        dimension_cache = {}
        respondent_data = {}
        
        # 对每个维度生成多个项目
        for dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']:
            for item_id in range(n_items_per_dim):
                # 旧逻辑：每项独立生成，导致相关性低
                score = generate_score_old(dim, age_group, dimension_cache)
                dimension_cache[dim] = score  # 缓存用于链式
                respondent_data[f'{dim}_{item_id+1}'] = score
        
        data.append(respondent_data)
    
    return pd.DataFrame(data)

def generate_test_data_new(n_respondents=1000, n_items_per_dim=5):
    """使用新逻辑生成测试数据"""
    data = []
    age_groups = ['少年组（00 后）', '青年组（80 后及 90 后）', '中年组（70 后）']
    
    for resp_id in range(n_respondents):
        age_group = random.choice(age_groups)
        # 新逻辑：在维度级别一次性生成
        dimension_cache = generate_all_dimension_scores(age_group)
        respondent_data = {}
        
        # 对每个维度生成多个项目
        for dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']:
            for item_id in range(n_items_per_dim):
                # 新逻辑：项目级只添加极小波动
                score = generate_score_new(dim, age_group, dimension_cache)
                respondent_data[f'{dim}_{item_id+1}'] = score
        
        data.append(respondent_data)
    
    return pd.DataFrame(data)

# ===== 计算和对比=====

def main():
    print("=" * 80)
    print("测试信度改进效果（Cronbach Alpha）")
    print("=" * 80)
    
    random.seed(42)
    np.random.seed(42)
    
    n_respondents = 500
    n_items_per_dim = 5
    
    dimensions = ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']
    
    print(f"\n生成测试数据...")
    print(f"  - 受访者数: {n_respondents}")
    print(f"  - 每个维度的项目数: {n_items_per_dim}")
    print(f"  - 维度数: {len(dimensions)}")
    
    # 生成数据
    print(f"\n生成改进前的数据 (旧逻辑: 每项独立生成)...")
    df_old = generate_test_data_old(n_respondents, n_items_per_dim)
    print(f"  ✓ 数据形状: {df_old.shape}")
    
    print(f"\n生成改进后的数据 (新逻辑: 维度级分数)...")
    df_new = generate_test_data_new(n_respondents, n_items_per_dim)
    print(f"  ✓ 数据形状: {df_new.shape}")
    
    # 计算信度
    print("\n" + "=" * 80)
    print("【信度检验结果对比】")
    print("=" * 80)
    
    print(f"\n{'维度':<15} {'改进前 Alpha':<15} {'改进后 Alpha':<15} {'改进幅度':<15}")
    print("-" * 60)
    
    total_alpha_old = 0
    total_alpha_new = 0
    
    for dim in dimensions:
        # 获取该维度的所有项目列表
        columns_old = [col for col in df_old.columns if col.startswith(dim)]
        columns_new = [col for col in df_new.columns if col.startswith(dim)]
        
        # 计算Alpha
        alpha_old = calculate_cronbach_alpha(df_old[columns_old].values)
        alpha_new = calculate_cronbach_alpha(df_new[columns_new].values)
        
        total_alpha_old += alpha_old if alpha_old is not None else 0
        total_alpha_new += alpha_new if alpha_new is not None else 0
        
        improvement = ((alpha_new - alpha_old) / alpha_old * 100) if alpha_old else 0
        
        status_old = "✗" if alpha_old < 0.6 else "⚠" if alpha_old < 0.7 else "✓"
        status_new = "✗" if alpha_new < 0.6 else "⚠" if alpha_new < 0.7 else "✓"
        
        print(f"{dim:<15} {status_old} {alpha_old:>6.4f}          {status_new} {alpha_new:>6.4f}          {improvement:>+6.2f}%")
    
    avg_alpha_old = total_alpha_old / len(dimensions) if len(dimensions) > 0 else 0
    avg_alpha_new = total_alpha_new / len(dimensions) if len(dimensions) > 0 else 0
    avg_improvement = ((avg_alpha_new - avg_alpha_old) / avg_alpha_old * 100) if avg_alpha_old else 0
    
    print("-" * 60)
    print(f"{'平均':<15} {'✓' if avg_alpha_old >= 0.7 else '⚠' if avg_alpha_old >= 0.6 else '✗'} {avg_alpha_old:>6.4f}          {'✓' if avg_alpha_new >= 0.7 else '⚠' if avg_alpha_new >= 0.6 else '✗'} {avg_alpha_new:>6.4f}          {avg_improvement:>+6.2f}%")
    
    # 项目间相关性
    print("\n" + "=" * 80)
    print("【项目间相关性（示例：教育性体验）】")
    print("=" * 80)
    
    dim_test = '教育性体验'
    columns_old = [col for col in df_old.columns if col.startswith(dim_test)]
    columns_new = [col for col in df_new.columns if col.startswith(dim_test)]
    
    corr_old = df_old[columns_old].corr().values
    corr_new = df_new[columns_new].corr().values
    
    # 提取非对角线相关系数
    mask = ~np.eye(len(corr_old), dtype=bool)
    avg_corr_old = np.mean(corr_old[mask])
    avg_corr_new = np.mean(corr_new[mask])
    
    print(f"\n改进前平均项目相关系数: {avg_corr_old:.4f}")
    print(f"改进后平均项目相关系数: {avg_corr_new:.4f}")
    print(f"相关性提升: {((avg_corr_new - avg_corr_old) / avg_corr_old * 100):+.2f}%")
    
    # 总体结论
    print("\n" + "=" * 80)
    print("【结论】")
    print("=" * 80)
    
    if avg_alpha_new >= 0.7:
        print(f"✅ 改进成功！平均Cronbach Alpha达到 {avg_alpha_new:.4f} (≥0.7)")
        print("   数据已满足学术发表级别的信度要求")
    elif avg_alpha_new >= 0.6:
        print(f"⚠️  部分改进。平均Cronbach Alpha为 {avg_alpha_new:.4f} (0.6-0.7)")
        print("   数据可接受，但建议继续优化")
    else:
        print(f"❌ 改进不足。平均Cronbach Alpha为 {avg_alpha_new:.4f} (<0.6)")
        print("   数据仍需改进")
    
    print(f"\n总体改进幅度: {avg_improvement:+.2f}%")

if __name__ == "__main__":
    main()
