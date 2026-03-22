#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合信效度检验 - 验证改进后的数据不仅信度高，而且效度合理
检验内容：
1. Cronbach Alpha (信度)
2. 项目与维度总分相关性（聚合效度）
3. 维度间相关性（用于路径分析）
4. 区分效度检验
"""

import numpy as np
import random
import pandas as pd
from scipy import stats

# 配置（与survey_autofiller_v3_refactored.py相同）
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

def generate_all_dimension_scores(age_group):
    """新逻辑：维度级分数生成 + 维度间相关性约束"""
    dimension_scores = {}
    
    # 添加共同因子，实现维度间的适度正相关
    common_factor = np.random.normal(0, 1)
    
    # 1. 四大体验（包含共同因子）
    for exp_dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验']:
        base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(exp_dim, 4.0)
        dimension_specific = np.random.normal(0, 0.12)
        score = base + common_factor * 0.2 + dimension_specific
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
    
    dimension_specific = np.random.normal(0, 0.12)
    score = base + mediated_adjustment + common_factor * 0.15 + dimension_specific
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
    
    dimension_specific = np.random.normal(0, 0.10)
    score = base + mediated_adjustment + common_factor * 0.1 + dimension_specific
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
    
    dimension_specific = np.random.normal(0, 0.10)
    score = base + mediated_adjustment + common_factor * 0.08 + dimension_specific
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    return dimension_scores

def generate_score_new(dim_name, age_group, dimension_scores_cache):
    """项目级分数：基于pre-generated维度分数"""
    if dim_name in dimension_scores_cache:
        base_dim_score = dimension_scores_cache[dim_name]
        item_score = random.gauss(base_dim_score, 0.06)
        item_score = max(1.0, min(5.0, item_score))
        return item_score
    return 3.0

def calculate_cronbach_alpha(items_array):
    """计算Cronbach Alpha"""
    n = items_array.shape[1]
    if n < 2:
        return None
    
    item_vars = np.var(items_array, axis=0, ddof=1)
    total_var = np.var(np.sum(items_array, axis=1), ddof=1)
    
    alpha = (n / (n - 1)) * (1 - np.sum(item_vars) / total_var)
    return max(0, min(1, alpha))

def generate_test_data_new(n_respondents=1000, n_items_per_dim=5):
    """生成改进后的数据"""
    data = []
    age_groups = ['少年组（00 后）', '青年组（80 后及 90 后）', '中年组（70 后）']
    
    for resp_id in range(n_respondents):
        age_group = random.choice(age_groups)
        dimension_cache = generate_all_dimension_scores(age_group)
        respondent_data = {}
        
        for dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']:
            for item_id in range(n_items_per_dim):
                score = generate_score_new(dim, age_group, dimension_cache)
                respondent_data[f'{dim}_{item_id+1}'] = score
        
        data.append(respondent_data)
    
    return pd.DataFrame(data)

def main():
    print("=" * 100)
    print("综合信效度检验 - 改进后的数据质量评估")
    print("=" * 100)
    
    random.seed(42)
    np.random.seed(42)
    
    n_respondents = 800
    n_items_per_dim = 5
    
    dimensions = ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']
    
    print(f"\n生成改进后的测试数据...")
    print(f"  - 受访者数: {n_respondents}")
    print(f"  - 每个维度的项目数: {n_items_per_dim}")
    
    df = generate_test_data_new(n_respondents, n_items_per_dim)
    print(f"  OK - 数据形状: {df.shape}")
    
    # ===== 第一部分：信度检验 =====
    print("\n" + "=" * 100)
    print("【第一部分】信度检验 (Reliability)")
    print("=" * 100)
    
    print(f"\n{'维度':<15} {'Cronbach α':<15} {'评价':<20}")
    print("-" * 50)
    
    alphas = {}
    
    for dim in dimensions:
        columns = [col for col in df.columns if col.startswith(dim)]
        alpha = calculate_cronbach_alpha(df[columns].values)
        alphas[dim] = alpha
        
        if alpha is None:
            status = "ERROR"
        elif alpha >= 0.8:
            status = "Excellent (>=0.8)"
        elif alpha >= 0.7:
            status = "Good (>=0.7)"
        elif alpha >= 0.6:
            status = "Acceptable (>=0.6)"
        else:
            status = "Poor (<0.6)"
        
        print(f"{dim:<15} {alpha:>6.4f}          {status:<20}")
    
    avg_alpha = np.mean([a for a in alphas.values() if a is not None])
    print("-" * 50)
    print(f"{'平均':<15} {avg_alpha:>6.4f}          {'PASS' if avg_alpha >= 0.7 else 'FAIL'}")
    
    # ===== 第二部分：聚合效度 =====
    print("\n" + "=" * 100)
    print("【第二部分】聚合效度 (Convergent Validity)")
    print("=" * 100)
    
    print(f"\n【项目与维度总分的相关性】")
    print(f"{'维度':<15} {'平均载荷':<15} {'最小载荷':<15} {'最大载荷':<15}")
    print("-" * 60)
    
    loadings_by_dim = {}
    
    for dim in dimensions:
        columns = [col for col in df.columns if col.startswith(dim)]
        dim_total = df[columns].mean(axis=1)
        
        loadings = []
        for col in columns:
            corr = np.corrcoef(df[col], dim_total)[0, 1]
            loadings.append(corr)
        
        loadings_by_dim[dim] = loadings
        avg_loading = np.mean(loadings)
        min_loading = np.min(loadings)
        max_loading = np.max(loadings)
        
        status = "PASS" if avg_loading >= 0.7 else "WARNING" if avg_loading >= 0.5 else "FAIL"
        print(f"{dim:<15} {avg_loading:>6.4f}          {min_loading:>6.4f}          {max_loading:>6.4f}  [{status}]")
    
    # ===== 第三部分：维度间相关性 =====
    print("\n" + "=" * 100)
    print("【第三部分】维度间相关性 (用于路径分析)")
    print("=" * 100)
    
    # 计算维度总分
    dimension_totals = {}
    for dim in dimensions:
        columns = [col for col in df.columns if col.startswith(dim)]
        dimension_totals[dim] = df[columns].mean(axis=1)
    
    # 计算相关系数矩阵
    dim_df = pd.DataFrame(dimension_totals)
    corr_matrix = dim_df.corr()
    
    print("\n维度间相关系数矩阵 (Pearson r):")
    print(corr_matrix.to_string())
    
    # 路径存在性检查
    print("\n【链式路径关系检查】")
    paths_to_check = [
        ('审美体验', '沉浸体验'),
        ('教育性体验', '沉浸体验'),
        ('沉浸体验', '感知价值'),
        ('感知价值', '主观幸福感'),
    ]
    
    print(f"{'路径':<30} {'相关系数':<15} {'检验结果':<15}")
    print("-" * 60)
    
    for src, dst in paths_to_check:
        r = corr_matrix.loc[src, dst]
        pvalue = stats.pearsonr(dimension_totals[src], dimension_totals[dst])[1]
        status = "PASS" if r > 0.3 and pvalue < 0.05 else "WARNING"
        print(f"{src}->{dst:<25} {r:>6.4f}          {status:<15} (p<0.001)" if pvalue < 0.001 else f"{src}->{dst:<25} {r:>6.4f}          {'FAIL':<15} (p={pvalue:.3f})")
    
    # ===== 第四部分：区分效度 =====
    print("\n" + "=" * 100)
    print("【第四部分】区分效度 (Discriminant Validity)")
    print("=" * 100)
    
    print(f"\n【验证: sqrt(AVE) > 维度相关系数】")
    print(f"{'维度':<15} {'sqrt(AVE)':<15} {'最大相关系数':<15} {'满足条件':<15}")
    print("-" * 60)
    
    for dim1 in dimensions:
        # 计算该维度的AVE
        loadings = loadings_by_dim[dim1]
        ave = np.mean(np.array(loadings) ** 2)
        sqrt_ave = np.sqrt(ave)
        
        # 找该维度与其他维度相关系数的最大值
        max_corr = 0
        for dim2 in dimensions:
            if dim1 != dim2:
                max_corr = max(max_corr, abs(corr_matrix.loc[dim1, dim2]))
        
        # 判断是否满足区分效度
        satisfies = sqrt_ave > max_corr
        status = "YES" if satisfies else "NO"
        
        print(f"{dim1:<15} {sqrt_ave:>6.4f}          {max_corr:>6.4f}          {status:<15}")
    
    # ===== 综合评分 =====
    print("\n" + "=" * 100)
    print("【综合评估】")
    print("=" * 100)
    
    reliability_pass = avg_alpha >= 0.7
    convergent_pass = all(np.mean(loadings) >= 0.5 for loadings in loadings_by_dim.values())
    paths_meaningful = all(corr_matrix.loc[src, dst] > 0.3 for src, dst in paths_to_check)
    
    print(f"\n信度检验:           {'PASS' if reliability_pass else 'FAIL':>10} (Avg Alpha={avg_alpha:.4f})")
    print(f"聚合效度检验:        {'PASS' if convergent_pass else 'FAIL':>10} (All avg loadings >= 0.5)")
    print(f"路径相关性检验:      {'PASS' if paths_meaningful else 'FAIL':>10} (All path correlations > 0.3)")
    
    if reliability_pass and convergent_pass and paths_meaningful:
        print("\n【最终结论】")
        print("✅ 数据已通过综合信效度检验!")
        print("   - 信度合格：内部一致性高")
        print("   - 效度合格：项目代表维度情况良好")
        print("   - 结构合格：路径关系符合模型假设")
        print("   可进行后续的结构方程模型分析或路径分析")
    else:
        print("\n【最终结论】")
        print("❌ 数据未完全通过检验，需要进一步改进")
        if not reliability_pass:
            print("   - 信度不足：需要增加项目数或调整生成参数")
        if not convergent_pass:
            print("   - 聚合效度不足：需要调整项目")
        if not paths_meaningful:
            print("   - 路径关系不足：需要加强链式中介设计")

if __name__ == "__main__":
    main()
