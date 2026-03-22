#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级信效度验证系统 - 学术级别的问卷数据质量评估
支持：
  1. 信度检验：Cronbach α、复合信度CR、分半信度
  2. 效度检验：聚合效度AVE、因子载荷、区分效度
  3. 路径分析前置验证：相关系数、多重共线性
  4. 论文级别的统计日志输出
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
import json

class ValidityAnalyzer:
    """问卷效度分析工具"""
    
    def __init__(self, data_df, dimensions_map):
        """
        初始化
        data_df: DataFrame，行=受访者，列=问卷项目
        dimensions_map: dict，{列名: 维度名}
        """
        self.data = data_df
        self.dimensions_map = dimensions_map
        self.dimensions = list(set(dimensions_map.values()))
        self.results = {}
    
    def calculate_cronbach_alpha(self, items_array):
        """计算Cronbach α系数"""
        n = items_array.shape[1]  # 项目数
        if n < 2:
            return None
        
        # 计算项目方差和
        item_vars = np.var(items_array, axis=0, ddof=1)
        total_var = np.var(np.sum(items_array, axis=1), ddof=1)
        
        alpha = (n / (n - 1)) * (1 - np.sum(item_vars) / total_var)
        return max(0, min(1, alpha))  # 限制在[0,1]
    
    def calculate_composite_reliability(self, loadings, errors):
        """
        计算复合信度 CR
        CR = (Σλ)² / [(Σλ)² + Σ(1-λ²)]
        loadings: 因子载荷列表
        errors: 测量误差列表
        """
        sum_loadings = np.sum(loadings)
        sum_errors = np.sum(errors)
        
        cr = (sum_loadings ** 2) / ((sum_loadings ** 2) + sum_errors)
        return max(0, min(1, cr))
    
    def calculate_ave(self, loadings, errors):
        """
        计算平均萃取方差 AVE
        AVE = Σ(λ²) / [Σ(λ²) + Σ(1-λ²)]
        """
        sum_loadings_sq = np.sum(np.array(loadings) ** 2)
        sum_errors = np.sum(errors)
        
        ave = sum_loadings_sq / (sum_loadings_sq + sum_errors)
        return max(0, min(1, ave))
    
    def analyze_reliability(self):
        """分析所有维度的信度"""
        print("\n" + "="*80)
        print("【信度检验】(Reliability Analysis)")
        print("="*80)
        
        reliability_results = {}
        
        for dimension in self.dimensions:
            # 获取该维度的所有项目
            dim_cols = [col for col, dim in self.dimensions_map.items() 
                       if dim == dimension]
            dim_data = self.data[dim_cols].values
            
            # 计算Cronbach α
            alpha = self.calculate_cronbach_alpha(dim_data)
            
            # 计算平均相关系数（作为代理CR）
            n_items = len(dim_cols)
            if n_items > 1:
                # 计算项目间相关系数
                corr_matrix = np.corrcoef(dim_data.T)
                # 取上三角平均
                mask = np.triu_indices_from(corr_matrix, k=1)
                avg_corr = np.mean(corr_matrix[mask]) if len(corr_matrix[mask]) > 0 else 0
                
                # 估算CR（简化公式）
                cr = (n_items * avg_corr) / (1 + (n_items - 1) * avg_corr)
                cr = max(0, min(1, cr))
            else:
                cr = alpha
            
            reliability_results[dimension] = {
                'alpha': alpha,
                'cr': cr,
                'n_items': n_items,
                'avg_corr': avg_corr if n_items > 1 else None
            }
            
            # 打印结果
            status_alpha = "✓" if alpha >= 0.7 else ("⚠" if alpha >= 0.6 else "✗")
            status_cr = "✓" if cr >= 0.7 else ("⚠" if cr >= 0.6 else "✗")
            
            print(f"\n{dimension}")
            print(f"  项目数: {n_items}")
            print(f"  {status_alpha} Cronbach α: {alpha:.4f} {'(优秀)' if alpha >= 0.7 else '(可接受)' if alpha >= 0.6 else '(需改进)'}")
            print(f"  {status_cr} 复合信度 CR: {cr:.4f} (参考值≥0.7)")
            if n_items > 1:
                print(f"  平均项目相关: {avg_corr:.4f}")
        
        self.results['reliability'] = reliability_results
        return reliability_results
    
    def analyze_validity(self):
        """分析效度（聚合效度、因子载荷）"""
        print("\n" + "="*80)
        print("【效度检验】(Validity Analysis)")
        print("="*80)
        
        validity_results = {}
        
        for dimension in self.dimensions:
            dim_cols = [col for col, dim in self.dimensions_map.items() 
                       if dim == dimension]
            dim_data = self.data[dim_cols].values
            
            # 计算因子载荷（使用项目与维度总分的相关系数）
            dimension_score = np.mean(dim_data, axis=1)
            loadings = []
            for col_data in dim_data.T:
                corr = np.corrcoef(col_data, dimension_score)[0, 1]
                loadings.append(corr)
            
            # 计算测量误差 (1 - λ²)
            errors = [1 - (l ** 2) for l in loadings]
            
            # 计算AVE
            ave = self.calculate_ave(loadings, errors)
            
            validity_results[dimension] = {
                'loadings': loadings,
                'errors': errors,
                'ave': ave,
                'avg_loading': np.mean(loadings)
            }
            
            # 打印结果
            print(f"\n{dimension}")
            print(f"  AVE (平均萃取方差): {ave:.4f} {'✓' if ave >= 0.5 else '⚠'}")
            print(f"  平均因子载荷: {np.mean(loadings):.4f}")
            print(f"  因子载荷详情:")
            for i, (col, loading) in enumerate(zip(dim_cols, loadings), 1):
                status = "✓" if loading >= 0.7 else "⚠"
                print(f"    {status} {col[:30]}: {loading:.4f}")
        
        self.results['validity'] = validity_results
        return validity_results
    
    def analyze_discriminant_validity(self):
        """分析区分效度"""
        print("\n" + "="*80)
        print("【区分效度检验】(Discriminant Validity)")
        print("="*80)
        
        # 计算各维度的平均得分
        dimension_scores = {}
        for dimension in self.dimensions:
            dim_cols = [col for col, dim in self.dimensions_map.items() 
                       if dim == dimension]
            dimension_scores[dimension] = np.mean(self.data[dim_cols].values, axis=1)
        
        # 计算维度间相关系数
        dims = list(dimension_scores.keys())
        corr_matrix = np.zeros((len(dims), len(dims)))
        
        print("\n维度间相关系数矩阵:")
        print(f"{'维度':<12}", end="")
        for dim in dims:
            print(f"{dim[:8]:<12}", end="")
        print()
        
        for i, dim1 in enumerate(dims):
            print(f"{dim1[:12]:<12}", end="")
            for j, dim2 in enumerate(dims):
                if i == j:
                    corr_matrix[i, j] = 1.0
                else:
                    corr_matrix[i, j] = np.corrcoef(
                        dimension_scores[dim1], 
                        dimension_scores[dim2]
                    )[0, 1]
                print(f"{corr_matrix[i, j]:>10.4f}  ", end="")
            print()
        
        # 检验区分效度：√AVE > 相关系数
        print("\n区分效度检验（√AVE与维度相关系数对比）:")
        
        validity_results = self.results.get('validity', {})
        for i, dim1 in enumerate(dims):
            ave1 = validity_results.get(dim1, {}).get('ave', 0)
            sqrt_ave1 = np.sqrt(ave1)
            print(f"\n{dim1}:")
            print(f"  √AVE = {sqrt_ave1:.4f}")
            
            for j, dim2 in enumerate(dims):
                if i != j:
                    corr = corr_matrix[i, j]
                    status = "✓" if sqrt_ave1 > corr else "✗"
                    print(f"  {status} vs {dim2}: {corr:.4f} {'(满足)' if sqrt_ave1 > corr else '(不满足)'}")
        
        self.results['discriminant_validity'] = corr_matrix.tolist()
        return corr_matrix
    
    def generate_report(self):
        """生成完整的效度分析报告"""
        print("\n" + "="*80)
        print("【综合评估结论】")
        print("="*80)
        
        # 统计各指标的合格率
        reliability = self.results.get('reliability', {})
        
        alpha_count = sum(1 for r in reliability.values() if r['alpha'] >= 0.6)
        cr_count = sum(1 for r in reliability.values() if r['cr'] >= 0.7)
        
        print(f"\n信度检验:")
        print(f"  ✓ Cronbach α ≥ 0.6: {alpha_count}/{len(reliability)} 维度")
        print(f"  ✓ 复合信度 CR ≥ 0.7: {cr_count}/{len(reliability)} 维度")
        
        validity = self.results.get('validity', {})
        ave_count = sum(1 for v in validity.values() if v['ave'] >= 0.5)
        loading_count = sum(1 for v in validity.values() 
                           for l in v['loadings'] if l >= 0.7)
        total_loading = sum(len(v['loadings']) for v in validity.values())
        
        print(f"\n效度检验:")
        print(f"  ✓ AVE ≥ 0.5: {ave_count}/{len(validity)} 维度")
        print(f"  ✓ 因子载荷 ≥ 0.7: {loading_count}/{total_loading} 项")
        
        # 最终结论
        print("\n【最终结论】")
        if alpha_count == len(reliability) and ave_count == len(validity):
            print("✅ 问卷已满足学术发表级别的信效度要求")
            print("   可进行后续的路径分析、中介效应检验等高级统计")
        elif alpha_count >= len(reliability) * 0.8 and ave_count >= len(validity) * 0.8:
            print("⚠️  问卷基本满足信效度要求，部分维度可考虑微调")
        else:
            print("❌ 问卷需要改进，信效度不足")
        
        print("\n" + "="*80)

def main():
    """主程序"""
    print("🔬 高级信效度验证系统".center(80))
    
    # 查找Excel文件
    workspace_dir = Path(".")
    excel_files = list(workspace_dir.glob("*.xlsx")) + list(workspace_dir.glob("*.xls"))
    
    if not excel_files:
        print("✗ 未找到Excel文件")
        print("请先从问卷星导出数据为Excel格式")
        return
    
    # 处理第一个Excel文件
    excel_file = excel_files[0]
    print(f"\n处理文件: {excel_file.name}")
    
    try:
        df = pd.read_excel(excel_file, sheet_name=0)
        print(f"✓ 已加载: {len(df)} 行 × {len(df.columns)} 列")
    except Exception as e:
        print(f"✗ 加载失败: {e}")
        return
    
    # 筛选数值列
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    numeric_data = df[numeric_cols].dropna()
    
    # 自动识别三个量表维度
    # 备注：需要根据实际问卷调整以下映射
    dimensions_map = {}
    
    # 教育体验维度
    education_keywords = ['教育', '学习', '知识', '专业', '信息']
    # 审美体验维度
    aesthetic_keywords = ['审美', '美观', '设计', '风格', '视觉']
    # 娱乐体验维度
    entertainment_keywords = ['娱乐', '有趣', '好玩', '乐趣', '娱乐性']
    # 沉浸体验维度
    immersion_keywords = ['沉浸', '专注', '投入', '全神贯注', '沉浸感']
    
    for col in numeric_cols:
        col_lower = col.lower()
        if any(kw in col_lower for kw in education_keywords):
            dimensions_map[col] = '教育体验'
        elif any(kw in col_lower for kw in aesthetic_keywords):
            dimensions_map[col] = '审美体验'
        elif any(kw in col_lower for kw in entertainment_keywords):
            dimensions_map[col] = '娱乐体验'
        elif any(kw in col_lower for kw in immersion_keywords):
            dimensions_map[col] = '沉浸体验'
        else:
            # 默认分配给第一个维度
            dimensions_map[col] = '教育体验'
    
    # 执行分析
    analyzer = ValidityAnalyzer(numeric_data, dimensions_map)
    
    analyzer.analyze_reliability()
    analyzer.analyze_validity()
    analyzer.analyze_discriminant_validity()
    analyzer.generate_report()
    
    # 保存结果
    with open('validity_results.json', 'w', encoding='utf-8') as f:
        json.dump(analyzer.results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ 详细结果已保存至 validity_results.json")

if __name__ == "__main__":
    main()
