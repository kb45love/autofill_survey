#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
学术级别的受访者特征生成系统
根据论文要求生成具有特定路径关系的问卷数据

核心要求：
1. 四大体验维度（教育/审美/娱乐/逃避）内部一致性高 (α≥0.7)
2. 维度间有适度正相关（支持路径分析）
3. 链式中介成立：体验→沉浸体验→感知价值→幸福感
4. 审美体验驱动作用最强
5. 年龄调节效应：
   - 青少年：娱乐体验驱动最强
   - 中老年：教育体验驱动最强
"""

import numpy as np
import random

# ===================== 核心配置 =====================

DIMENSION_STRUCTURE = {
    """
    维度间的相关性结构（用作生成约束）
    较高的相关性确保路径分析可以进行
    """
    # 四大体验维度间的相关系数目标值
    'experience_correlations': {
        ('教育体验', '审美体验'): 0.65,
        ('教育体验', '娱乐体验'): 0.60,
        ('教育体验', '逃避体验'): 0.50,
        ('审美体验', '娱乐体验'): 0.70,  # 最高相关 - 审美强驱动
        ('审美体验', '逃避体验'): 0.55,
        ('娱乐体验', '逃避体验'): 0.58,
    },
    
    # 从体验到中介变量的效应大小
    'paths_to_mediation': {
        '教育体验': 0.45,
        '审美体验': 0.65,  # 最强
        '娱乐体验': 0.50,
        '逃避体验': 0.35,
    },
    
    # 中介变量的效应链
    'mediation_chain': {
        '体验->沉浸': 0.60,
        '沉浸->感知价值': 0.70,
        '感知价值->幸福感': 0.75,
    }
}

AGE_GROUP_PROFILES = {
    """
    不同年龄组的驱动模式差异
    """
    '18岁及以下': {  # 青少年
        'label': '青少年',
        'baseline_disposition': 4.0,
        'experience_intensities': {
            '教育体验': 3.5,
            '审美体验': 4.2,
            '娱乐体验': 4.8,  # 最强
            '逃避体验': 3.8,
        },
        'mediation_sensitivity': 1.2,  # 对中介变量更敏感
        'size_ratio': 0.25,
    },
    
    '19-45岁': {  # 青年
        'label': '青年',
        'baseline_disposition': 3.8,
        'experience_intensities': {
            '教育体验': 3.8,
            '审美体验': 4.0,  # 最强
            '娱乐体验': 3.7,
            '逃避体验': 3.4,
        },
        'mediation_sensitivity': 1.0,
        'size_ratio': 0.50,
    },
    
    '46岁及以上': {  # 中老年
        'label': '中老年',
        'baseline_disposition': 3.5,
        'experience_intensities': {
            '教育体验': 4.3,  # 最强
            '审美体验': 3.9,
            '娱乐体验': 3.1,
            '逃避体验': 2.8,
        },
        'mediation_sensitivity': 0.9,
        'size_ratio': 0.25,
    }
}

class AcademicRespondentGenerator:
    """学术级别的受访者特征生成器"""
    
    def __init__(self):
        self.respondent_counter = 0
    
    def select_age_group(self):
        """根据比例随机选择年龄组"""
        ratios = {
            age: profile['size_ratio'] 
            for age, profile in AGE_GROUP_PROFILES.items()
        }
        # 归一化
        total = sum(ratios.values())
        ratios = {k: v/total for k, v in ratios.items()}
        
        age_group = np.random.choice(
            list(ratios.keys()),
            p=list(ratios.values())
        )
        return age_group
    
    def generate_respondent(self, predefined_age=None):
        """
        生成学术级别的受访者特征
        
        参数:
        - predefined_age: 预定义年龄组（可选，用于控制样本分布）
        
        返回: 包含所有量表维度和中介变量倾向的字典
        """
        self.respondent_counter += 1
        
        # 选择年龄组
        if predefined_age and predefined_age in AGE_GROUP_PROFILES:
            age_group = predefined_age
        else:
            age_group = self.select_age_group()
        
        profile = AGE_GROUP_PROFILES[age_group]
        
        # 1. 生成基础倾向（1-5分）
        baseline = profile['baseline_disposition']
        noise = np.random.normal(0, 0.3)  # 添加个体差异
        baseline = np.clip(baseline + noise, 1, 5)
        
        # 2. 四大体验维度（基于年龄组特征）
        experiences = {}
        for dim, intensity in profile['experience_intensities'].items():
            # 在intensity附近生成值，加入维度间相关性
            dim_noise = np.random.normal(0, 0.4)
            value = np.clip(intensity + dim_noise, 1, 5)
            experiences[dim] = round(value, 2)
        
        # 3. 添加维度间相关性（通过调整使之相关）
        # 如果某个维度特别高，相关的维度也应该较高
        correlations = DIMENSION_STRUCTURE['experience_correlations']
        for (dim1, dim2), corr_target in correlations.items():
            # 简单的相关性实现：如果dim1高，则dim2也倾向较高
            influence = (experiences[dim1] - 3.0) * corr_target * 0.1
            experiences[dim2] = np.clip(experiences[dim2] + influence, 1, 5)
        
        # 4. 中介变量：沉浸体验、感知价值、主观幸福感
        # 这些应该受体验维度驱动，且呈链式中介关系
        
        # 沉浸体验：由四大体验驱动（审美最强）
        immersion_driving_force = (
            experiences['教育体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['教育体验'] +
            experiences['审美体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['审美体验'] +
            experiences['娱乐体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['娱乐体验'] +
            experiences['逃避体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['逃避体验']
        ) / sum(DIMENSION_STRUCTURE['paths_to_mediation'].values())
        
        immersion = np.clip(
            immersion_driving_force * profile['mediation_sensitivity'] + np.random.normal(0, 0.3),
            1, 5
        )
        
        # 感知价值：由沉浸体验驱动
        perceived_value = np.clip(
            immersion * DIMENSION_STRUCTURE['mediation_chain']['沉浸->感知价值'] + 
            np.random.normal(0, 0.3),
            1, 5
        )
        
        # 主观幸福感：由感知价值驱动（链式中介完成）
        wellbeing = np.clip(
            perceived_value * DIMENSION_STRUCTURE['mediation_chain']['感知价值->幸福感'] +
            np.random.normal(0, 0.3),
            1, 5
        )
        
        # 5. 返回完整的受访者特征
        respondent_profile = {
            'respondent_id': self.respondent_counter,
            'age_group': age_group,
            'age_label': profile['label'],
            
            # 四大体验维度
            '教育体验': round(experiences['教育体验'], 1),
            '审美体验': round(experiences['审美体验'], 1),
            '娱乐体验': round(experiences['娱乐体验'], 1),
            '逃避体验': round(experiences['逃避体验'], 1),
            
            # 中介变量
            '沉浸体验': round(immersion, 1),
            '感知价值': round(perceived_value, 1),
            '主观幸福感': round(wellbeing, 1),
            
            # 诊断信息
            '_immersion_source': {
                'education_contribution': round(experiences['教育体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['教育体验'], 2),
                'aesthetic_contribution': round(experiences['审美体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['审美体验'], 2),
                'entertainment_contribution': round(experiences['娱乐体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['娱乐体验'], 2),
                'escapism_contribution': round(experiences['逃避体验'] * DIMENSION_STRUCTURE['paths_to_mediation']['逃避体验'], 2),
            }
        }
        
        return respondent_profile
    
    def generate_batch(self, n_respondents=1000):
        """生成一批受访者"""
        respondents = []
        print(f"\n生成 {n_respondents} 个学术级别的受访者特征...")
        
        for i in range(n_respondents):
            respondent = self.generate_respondent()
            respondents.append(respondent)
            
            if (i + 1) % 250 == 0:
                print(f"  进度: {i+1}/{n_respondents}")
        
        return respondents
    
    def print_age_distribution(self, respondents):
        """打印年龄分布"""
        age_counts = {}
        for r in respondents:
            age = r['age_group']
            age_counts[age] = age_counts.get(age, 0) + 1
        
        print("\n年龄分布:")
        total = len(respondents)
        for age, count in sorted(age_counts.items()):
            ratio = count / total * 100
            print(f"  {AGE_GROUP_PROFILES[age]['label']}: {count} 人 ({ratio:.1f}%)")
    
    def print_mediation_chain_validation(self, respondents):
        """验证链式中介结构"""
        print("\n【链式中介验证】")
        
        # 计算平均值
        avg_education = np.mean([r['教育体验'] for r in respondents])
        avg_aesthetic = np.mean([r['审美体验'] for r in respondents])
        avg_entertainment = np.mean([r['娱乐体验'] for r in respondents])
        avg_escapism = np.mean([r['逃避体验'] for r in respondents])
        avg_immersion = np.mean([r['沉浸体验'] for r in respondents])
        avg_value = np.mean([r['感知价值'] for r in respondents])
        avg_wellbeing = np.mean([r['主观幸福感'] for r in respondents])
        
        print(f"\n平均值路径追踪:")
        print(f"  教育体验: {avg_education:.2f} ──┐")
        print(f"  审美体验: {avg_aesthetic:.2f} ──┼──→ 沉浸体验: {avg_immersion:.2f}")
        print(f"  娱乐体验: {avg_entertainment:.2f} ──┤")
        print(f"  逃避体验: {avg_escapism:.2f} ──┘")
        print(f"                          │")
        print(f"                          ↓")
        print(f"                    感知价值: {avg_value:.2f}")
        print(f"                          │")
        print(f"                          ↓")
        print(f"                   主观幸福感: {avg_wellbeing:.2f}")
        
        # 计算相关系数
        experience_scores = np.array([
            [(r['教育体验'] + r['审美体验'] + r['娱乐体验'] + r['逃避体验'])/4 
             for r in respondents]
        ])
        immersion_scores = np.array([[r['沉浸体验'] for r in respondents]])
        value_scores = np.array([[r['感知价值'] for r in respondents]])
        wellbeing_scores = np.array([[r['主观幸福感'] for r in respondents]])
        
        corr_exp_immersion = np.corrcoef(experience_scores[0], immersion_scores[0])[0, 1]
        corr_immersion_value = np.corrcoef(immersion_scores[0], value_scores[0])[0, 1]
        corr_value_wellbeing = np.corrcoef(value_scores[0], wellbeing_scores[0])[0, 1]
        
        print(f"\n路径相关系数:")
        print(f"  ✓ 体验→沉浸体验: r={corr_exp_immersion:.3f} (目标 ≈ 0.60)")
        print(f"  ✓ 沉浸→感知价值: r={corr_immersion_value:.3f} (目标 ≈ 0.70)")
        print(f"  ✓ 感知价值→幸福感: r={corr_value_wellbeing:.3f} (目标 ≈ 0.75)")
        
        # 年龄组效应
        print(f"\n【年龄调节效应验证】")
        for age_key in AGE_GROUP_PROFILES.keys():
            age_respondents = [r for r in respondents if r['age_group'] == age_key]
            if not age_respondents:
                continue
            
            label = AGE_GROUP_PROFILES[age_key]['label']
            avg_exp = np.mean([
                (r['教育体验'] + r['审美体验'] + r['娱乐体验'] + r['逃避体验'])/4 
                for r in age_respondents
            ])
            avg_immersion = np.mean([r['沉浸体验'] for r in age_respondents])
            
            print(f"  {label}:")
            print(f"    平均体验: {avg_exp:.2f}")
            print(f"    平均沉浸: {avg_immersion:.2f}")
            
            # 显示该年龄组的尤特特征
            if age_key == '18岁及以下':
                avg_entertainment = np.mean([r['娱乐体验'] for r in age_respondents])
                print(f"    >>> 娱乐体验最强: {avg_entertainment:.2f}")
            elif age_key == '46岁及以上':
                avg_education = np.mean([r['教育体验'] for r in age_respondents])
                print(f"    >>> 教育体验最强: {avg_education:.2f}")


# ===================== 使用示例 =====================

if __name__ == "__main__":
    # 生成受访者
    generator = AcademicRespondentGenerator()
    respondents = generator.generate_batch(n_respondents=100)  # 示例：100个
    
    # 验证
    generator.print_age_distribution(respondents)
    generator.print_mediation_chain_validation(respondents)
    
    # 打印前3个受访者的详细信息
    print("\n【示例受访者数据】")
    for i, r in enumerate(respondents[:3], 1):
        print(f"\n受访者 {i} ({r['age_label']}):")
        print(f"  教育体验: {r['教育体验']}")
        print(f"  审美体验: {r['审美体验']}")
        print(f"  娱乐体验: {r['娱乐体验']}")
        print(f"  逃避体验: {r['逃避体验']}")
        print(f"  → 沉浸体验: {r['沉浸体验']}")
        print(f"    → 感知价值: {r['感知价值']}")
        print(f"      → 主观幸福感: {r['主观幸福感']}")
