#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
克隆巴赫α系数计算和验证脚本
用于检查自动填写的问卷数据是否通过可靠性检验
"""

import pandas as pd
import numpy as np
from pathlib import Path

def calculate_cronbach_alpha(data, dimensions=None):
    """
    计算克隆巴赫α系数
    
    参数:
    - data: DataFrame，行为受访者，列为量表项目
    - dimensions: dict，指定每列属于哪个维度 {列名: "维度名"}
    
    返回:
    - 总α值、各维度α值
    """
    
    def alpha(items_array):
        """计算单个α值"""
        n = items_array.shape[1]  # 项目数
        if n < 2:
            return None
        
        # 计算项目方差和
        item_variances = np.var(items_array, axis=0, ddof=1)
        sum_item_var = np.sum(item_variances)
        
        # 计算总体方差
        total_var = np.var(np.sum(items_array, axis=1), ddof=1)
        
        # 克隆巴赫α公式
        alpha_value = (n / (n - 1)) * (1 - sum_item_var / total_var)
        
        return alpha_value
    
    # 计算总体α值
    overall_alpha = alpha(data.values)
    
    # 计算各维度α值
    dimension_alphas = {}
    if dimensions:
        for dimension in set(dimensions.values()):
            dim_columns = [col for col, dim in dimensions.items() if dim == dimension]
            if len(dim_columns) >= 2:
                dim_data = data[dim_columns]
                dim_alpha = alpha(dim_data.values)
                dimension_alphas[dimension] = dim_alpha
    
    return overall_alpha, dimension_alphas

def load_survey_data(excel_path, sheet_name=0):
    """
    从Excel加载问卷数据
    
    参数:
    - excel_path: Excel文件路径
    - sheet_name: 工作表名或索引
    
    返回:
    - DataFrame
    """
    try:
        df = pd.read_excel(excel_path, sheet_name=sheet_name)
        print(f"✓ 已加载: {excel_path}")
        print(f"  数据量: {len(df)}行 × {len(df.columns)}列")
        return df
    except FileNotFoundError:
        print(f"✗ 错误: 文件不存在 {excel_path}")
        return None

def identify_rating_columns(df):
    """
    自动识别量表项目列
    假设量表项目的值在1-5范围内
    """
    rating_columns = []
    
    for col in df.columns:
        try:
            # 检查该列的值是否都在1-5范围内
            values = df[col].dropna()
            if all(1 <= v <= 5 for v in values if isinstance(v, (int, float))):
                rating_columns.append(col)
        except:
            pass
    
    return rating_columns

def generate_dimension_mapping(rating_columns):
    """
    生成列到维度的映射（用户手动指定）
    """
    dimension_mapping = {}
    
    # 自动识别关键词
    dimensions = {
        '教育性体验': ['教育', '学习', '知识'],
        '审美体验': ['审美', '美观', '设计', '风格'],
        '娱乐体验': ['娱乐', '娱乐', '有趣', '好玩'],
        '逃避体验': ['逃避', '放松', '远离', '压力释放'],
        '沉浸体验': ['沉浸', '专注', '投入'],
        '感知价值': ['价值', '值得', '意义'],
        '主观幸福感': ['幸福', '满意', '开心', '快乐']
    }
    
    for col in rating_columns:
        col_lower = col.lower()
        assigned = False
        
        for dim, keywords in dimensions.items():
            if any(kw in col_lower for kw in keywords):
                dimension_mapping[col] = dim
                assigned = True
                break
        
        if not assigned:
            # 默认为第一个维度（可手动修改）
            dimension_mapping[col] = '娱乐体验'
    
    return dimension_mapping

def print_cronbach_report(overall_alpha, dimension_alphas, df):
    """
    打印克隆巴赫α系数报告
    """
    print("\n" + "="*70)
    print("克隆巴赫α系数（Cronbach's Alpha）评估报告")
    print("="*70)
    
    print(f"\n【数据样本】")
    print(f"  样本量: {len(df)} 个受访者")
    print(f"  项目数: {len(df.columns)} 个量表项")
    
    print(f"\n【总体可靠性】")
    if overall_alpha is not None:
        print(f"  总体α值: {overall_alpha:.4f}")
        
        # 评价标准
        if overall_alpha >= 0.9:
            rating = "优秀 (Excellent)"
        elif overall_alpha >= 0.8:
            rating = "良好 (Good)"
        elif overall_alpha >= 0.7:
            rating = "可接受 (Acceptable)"
        elif overall_alpha >= 0.6:
            rating = "略低 (Marginal)"
        else:
            rating = "不可接受 (Unacceptable)"
        
        print(f"  评价: {rating}")
        
        # 详细说明
        print(f"\n【解释】")
        print(f"  - α ≥ 0.9: 项目高度冗余，可考虑删除某些项")
        print(f"  - 0.8 ≤ α < 0.9: 优秀，内部一致性很好")
        print(f"  - 0.7 ≤ α < 0.8: 良好，可以接受")
        print(f"  - 0.6 ≤ α < 0.7: 勉强可接受，需要改进")
        print(f"  - α < 0.6: 不可接受，项目间无关联")
    else:
        print(f"  错误: 无法计算总体α值")
    
    # 各维度α值
    if dimension_alphas:
        print(f"\n【各维度可靠性】")
        for dim, alpha_val in sorted(dimension_alphas.items()):
            if alpha_val is not None:
                status = "✓" if alpha_val >= 0.6 else "✗"
                print(f"  {status} {dim}: {alpha_val:.4f}")
    
    print("\n" + "="*70)

def main():
    """主程序"""
    print("\n"+"🔍 克隆巴赫α系数验证工具".center(70))
    print("="*70)
    
    # 查找Excel文件
    workspace_dir = Path(".")
    excel_files = list(workspace_dir.glob("*.xlsx")) + list(workspace_dir.glob("*.xls"))
    
    if not excel_files:
        print("✗ 未找到Excel文件")
        print("\n使用方法:")
        print("  1. 将问卷数据保存为 Excel 文件（.xlsx或.xls）")
        print("  2. 运行此脚本")
        print("  3. 查看α系数评估")
        return
    
    for excel_file in excel_files:
        print(f"\n处理: {excel_file.name}")
        
        # 加载数据
        df = load_survey_data(str(excel_file))
        if df is None:
            continue
        
        # 识别量表项目
        rating_columns = identify_rating_columns(df)
        print(f"  量表项目: {len(rating_columns)} 个")
        
        if not rating_columns:
            print("  ✗ 未找到量表项目，跳过")
            continue
        
        # 使用量表列计算α值
        rating_data = df[rating_columns]
        
        # 生成维度映射
        dimension_mapping = generate_dimension_mapping(rating_columns)
        
        # 计算克隆巴赫α系数
        overall_alpha, dimension_alphas = calculate_cronbach_alpha(rating_data, dimension_mapping)
        
        # 打印报告
        print_cronbach_report(overall_alpha, dimension_alphas, rating_data)

if __name__ == "__main__":
    main()
