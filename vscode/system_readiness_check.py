#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统就绪检查工具
验证所有必需的模块、文件和配置是否完成
"""

import os
import sys
import importlib
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    print("【1】Python版本检查")
    version = sys.version_info
    required = (3, 8)
    
    if version >= required:
        print(f"  ✅ Python {version.major}.{version.minor} (满足要求≥3.8)")
        return True
    else:
        print(f"  ❌ Python {version.major}.{version.minor} (需要≥3.8)")
        return False

def check_required_packages():
    """检查必需的Python包"""
    print("\n【2】必需包检查")
    required_packages = {
        'selenium': 'Selenium Web自动化',
        'numpy': '数值计算',
        'pandas': '数据处理',
        'scipy': '统计分析',
        'pyautogui': 'GUI自动化(可选)',
    }
    
    missing = []
    for package, description in required_packages.items():
        try:
            importlib.import_module(package)
            print(f"  ✅ {package:15} - {description}")
        except ImportError:
            print(f"  ❌ {package:15} - {description} (未安装)")
            missing.append(package)
    
    if missing:
        print(f"\n  💡 安装缺失的包:")
        print(f"     pip install {' '.join(missing)}")
        return False
    return True

def check_project_files():
    """检查项目文件"""
    print("\n【3】项目文件检查")
    
    required_files = {
        'survey_autofiller_v2.py': '简化版主程序(新)',
        'validator_advanced.py': '高级信效度验证',
        'check_cronbach_alpha.py': '快速α值检验',
        'respondent_generator_academic.py': '受访者特征生成器',
        'from selenium import webdriver.py': '原始主程序(备份)',
    }
    
    missing = []
    for filename, description in required_files.items():
        if os.path.exists(filename):
            print(f"  ✅ {filename:40} - {description}")
        else:
            print(f"  ⚠️  {filename:40} - {description} (未找到)")
            missing.append(filename)
    
    if 'survey_autofiller_v2.py' in missing:
        print("\n  ⚠️  关键文件缺失！请确保所有文件已创建")
        return False
    return True

def check_edgedriver():
    """检查Edge浏览器驱动"""
    print("\n【4】浏览器驱动检查")
    
    driver_path = r"E:/machine_learn/vibe coding/edgedriver/msedgedriver.exe"
    if os.path.exists(driver_path):
        print(f"  ✅ Edge Driver 已找到")
        print(f"     路径: {driver_path}")
        return True
    else:
        print(f"  ❌ Edge Driver 未找到")
        print(f"     预期路径: {driver_path}")
        print(f"  💡 下载: https://developer.microsoft.com/zh-cn/microsoft-edge/tools/webdriver/")
        return False

def check_survey_url():
    """检查问卷URL配置"""
    print("\n【5】问卷URL配置检查")
    
    # 读取主程序检查URL
    try:
        with open('survey_autofiller_v2.py', 'r', encoding='utf-8') as f:
            content = f.read()
            if 'SURVEY_URL = ' in content:
                print(f"  ✅ 问卷URL已配置")
                # 提取URL
                for line in content.split('\n'):
                    if 'SURVEY_URL = ' in line:
                        print(f"     {line.strip()}")
                        break
                return True
    except:
        pass
    
    print(f"  ⚠️  无法读取问卷URL配置")
    return False

def check_sample_excel():
    """检查是否存在示例Excel"""
    print("\n【6】样本数据检查")
    
    excel_files = list(Path('.').glob('*.xlsx')) + list(Path('.').glob('*.xls'))
    if excel_files:
        print(f"  ✅ 已检测到 {len(excel_files)} 个Excel文件:")
        for f in excel_files[:5]:  # 最多列5个
            print(f"     - {f.name}")
        return True
    else:
        print(f"  ℹ️  尚未导出Excel数据（首次运行时正常）")
        return True  # 这是可选的

def print_usage_guide():
    """打印使用指南"""
    print("\n" + "="*70)
    print("【使用指南】".center(70))
    print("="*70)
    
    print("""
运行流程：

1️⃣  第一次运行（自动填写问卷）
    python survey_autofiller_v2.py
    
    预期：
    - 浏览器自动打开问卷星
    - 自动填写200份问卷
    - 显示 "完成统计: xxx 成功 | xxx 失败"
    - 耗时：约1-2小时

2️⃣  导出数据（手动步骤）
    - 到问卷星后台下载所有回应数据
    - 导出为Excel: survey_data.xlsx
    - 放在当前目录(E:\\machine_learn\\vibe coding\\vscode)

3️⃣  验证数据质量（信效度）
    python validator_advanced.py
    
    预期输出：
    - 【信度检验】: α ≥ 0.6
    - 【效度检验】: AVE ≥ 0.5
    - 【区分效度检验】: √AVE > 相关系数
    - 【综合评估结论】: ✅ 数据满足学术要求

4️⃣  验证路径结构
    python respondent_generator_academic.py
    
    预期输出：
    - 【链式中介验证】: 相关系数符合预期
    - 【年龄调节效应验证】: 年龄组差异明显

5️⃣  论文分析（SPSS/AMOS）
    使用导出的数据进行：
    - SPSS Process Model 6 (链式中介)
    - 多组SEM模型 (年龄调节)
    """)

def print_troubleshooting():
    """打印常见问题解决"""
    print("\n" + "="*70)
    print("【常见问题】".center(70))
    print("="*70)
    
    print("""
Q1: selenium.common.exceptions.WebDriverException
A: Edge Driver 版本与浏览器版本不匹配
   解决: 下载与本机Edge匹配的驱动版本
   
Q2: pandas.errors.ParserError (读取Excel失败)
A: Excel文件可能损坏或格式不支持
   解决: 重新导出Excel，确保格式为.xlsx

Q3: α值仍然很低 (< 0.6)
A: 数据量不足或问卷设计有问题
   解决: 增加样本量到1000+，检查量表设计

Q4: 年龄调节效应不显著
A: 可能是样本在各年龄组分布不均
   解决: 调整survey_autofiller_v2.py中的年龄比例权重

Q5: 路径相关系数不符合预期
A: 受访者数据生成参数需微调
   解决: 编辑respondent_generator_academic.py中的DIMENSION_PATHS值
    """)

def main():
    """主检查函数"""
    print("\n" + "="*70)
    print("学术级别问卷系统 - 就绪检查".center(70))
    print("="*70)
    
    checks = [
        ("Python版本", check_python_version),
        ("必需包", check_required_packages),
        ("项目文件", check_project_files),
        ("浏览器驱动", check_edgedriver),
        ("问卷配置", check_survey_url),
        ("样本数据", check_sample_excel),
    ]
    
    results = {}
    for name, check_func in checks:
        try:
            results[name] = check_func()
        except Exception as e:
            print(f"  ❌ 检查异常: {e}")
            results[name] = False
    
    # 总结
    print("\n" + "="*70)
    print("【检查总结】".center(70))
    print("="*70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\n通过检查: {passed}/{total}")
    
    if passed == total:
        print("✅ 系统已准备就绪！可以开始运行问卷填写")
        print_usage_guide()
    elif passed >= total - 1:
        print("⚠️  系统基本就绪，但有1项需要注意")
        print_troubleshooting()
    else:
        print("❌ 系统配置不完整，请解决上述问题后重试")
        print_troubleshooting()
    
    print("\n" + "="*70)
    print("更多帮助请参考 ACADEMIC_IMPLEMENTATION_GUIDE.md")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
