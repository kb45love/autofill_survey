# -*- coding: utf-8 -*-
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

EDGE_DRIVER_PATH = r"E:/machine_learn/vibe coding/edgedriver/msedgedriver.exe"
url_survey = "https://v.wjx.cn/vm/hG0tRx4.aspx#"

def get_text(elem):
    text = (elem.text or '').strip()
    if text: return text
    for xpath in ['following-sibling::label', 'ancestor::label', 'preceding-sibling::label']:
        try:
            text = elem.find_element(By.XPATH, xpath).text.strip()
            if text: return text
        except: pass
    return (elem.get_attribute('value') or elem.get_attribute('title') or '').strip()

# 启动浏览器
service = Service(EDGE_DRIVER_PATH)
option = webdriver.EdgeOptions()
option.add_experimental_option('excludeSwitches', ['enable-automation'])
option.add_experimental_option('useAutomationExtension', False)
driver = webdriver.Edge(service=service, options=option)

try:
    # 打开问卷
    driver.get(url_survey)
    print("等待页面加载...")
    time.sleep(3)
    
    # 点击开始按钮
    print("尝试点击开始作答按钮...")
    try:
        start_btn = driver.find_element(By.CSS_SELECTOR, "div.slideChunkWord")
        driver.execute_script("arguments[0].click();", start_btn)
        print("✓ 已点击开始按钮")
        time.sleep(2)
    except:
        print("未找到开始按钮（可能已在问卷中）")
    
    # 等待题目出现
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, '[id^="div"]')))
    
    print("\n" + "="*60)
    print("【诊断】教育水平题目的选项文本")
    print("="*60)
    
    # 找所有题目容器
    containers = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    print(f"\n找到 {len(containers)} 个题目容器\n")
    
    # 页面所有题目
    print("【页面所有题目】:")
    for i, cont in enumerate(containers[:10]):
        title = cont.text.split('\n')[0][:60] if cont.text else '(空)'
        print(f"  [{i}] {title}")
    
    # 查找教育水平题
    print("\n【查找教育水平题】:")
    for cont in containers:
        cont_text = cont.text.strip()
        
        # 灵活匹配
        if '教育' in cont_text and ('水平' in cont_text or '学历' in cont_text):
            print(f"\n✓ 找到教育相关题目!")
            print(f"  完整题目文本:\n{cont_text}\n")
            
            # 获取所有选项
            options = cont.find_elements(By.CSS_SELECTOR, 'input[type="radio"], label.ui-radio, .ui-radio, a[class*="radio"]')
            print(f"  找到 {len(options)} 个选项\n")
            
            print("  【选项文本详情】:")
            print("  " + "-"*50)
            
            for idx, opt in enumerate(options):
                opt_text = get_text(opt)
                tag_name = opt.tag_name
                classes = opt.get_attribute('class') or ''
                value = opt.get_attribute('value') or ''
                
                print(f"\n  选项 {idx+1}:")
                print(f"    标签: {tag_name}")
                print(f"    get_text(): '{opt_text}'")
                print(f"    class: '{classes}'")
                print(f"    value: '{value}'")
                print(f"    text属性: '{opt.text}'")
                
                # 尝试多种方式获取文本
                try:
                    label = opt.find_element(By.XPATH, 'following-sibling::label')
                    print(f"    following-sibling::label: '{label.text}'")
                except:
                    pass
                
                try:
                    parent = opt.find_element(By.XPATH, 'ancestor::label')
                    print(f"    ancestor::label: '{parent.text}'")
                except:
                    pass
            
            print("\n" + "="*60)
            print("【对比EDUCATION_CONFIG】:")
            EDUCATION_CONFIG = {'高中及以下': 0.4, '专科和本科': 1.8, '硕士及以上': 1.0}
            print(f"当前配置: {EDUCATION_CONFIG}")
            print("\n配置中的key是否在实际选项中找到:")
            
            all_option_texts = [get_text(opt).strip() for opt in options]
            for config_key in EDUCATION_CONFIG.keys():
                found = False
                for opt_text in all_option_texts:
                    if config_key.replace(' ', '') in opt_text.replace(' ', ''):
                        found = True
                        print(f"  ✓ '{config_key}' 匹配到选项: '{opt_text}'")
                        break
                if not found:
                    print(f"  ✗ '{config_key}' 未找到匹配")
            
            break
    else:
        print("\n✗ 未找到教育水平题目")
    
finally:
    driver.quit()
    print("\n浏览器已关闭\n")
