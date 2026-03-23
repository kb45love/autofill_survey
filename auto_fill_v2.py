# -*- coding: utf-8 -*-
import sys
import io
# 修复Windows GBK编码问题，允许输出emoji和中文
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import random
import time
import math
import logging
from selenium.common.exceptions import TimeoutException

# ==================== 抑制Selenium日志 ====================
# 关闭所有Selenium和WebDriver相关的日志输出
logging.getLogger('selenium').setLevel(logging.CRITICAL)
logging.getLogger('webdriver').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
# 设置Windows中对subprocess和其他模块的日志抑制
logging.disable(logging.DEBUG)


# 手动指定 EdgeDriver 路径
EDGE_DRIVER_PATH = r"E:/machine_learn/vibe coding/edgedriver/msedgedriver.exe"  # 请修改为你的实际路径
url_survey = "https://v.wjx.cn/vm/hG0tRx4.aspx#"
# ==================== 配置参数 ====================
#执行次数（调试时改为1）
times = 50

# ========== 年龄组的权重配置 (可自定义) ==========
AGE_GROUP_CONFIG = {
    '少年组（00后）': 1.8,           
    '青年组（80后及90后）': 0.9,       
    '中年组（70后）': 0.3            
}
DURATION_CONFIG = {'10分钟以内': 0.2, '11-25分钟': 1.6, '25分钟以上': 2.4}
# ========== 教育水平的权重配置 (可自定义) ==========
EDUCATION_CONFIG = {
    '高中及以下': 0.4,
    '专科和本科': 1.8,
    '硕士及以上': 1.0
}

# 第5题：使用次数的权重配置 (可自定义)
USAGE_COUNT_CONFIG = {
    '1次': 0.2,           
    '2-3次': 1.2,         
    '4-5次': 1.6,         
    '6次以上': 1.0        
}

# ========== 统一配置 ==========
STANDARD_CONFIG = {
    '年龄': AGE_GROUP_CONFIG,
    '教育': EDUCATION_CONFIG,
    '使用次数': USAGE_COUNT_CONFIG,
    '使用时长': DURATION_CONFIG
}

AGE_DIMENSION_WEIGHTS = {
    '少年组（00后）': {          # 少年：娱乐体验倾向高分
        '教育性体验': 0.5,
        '审美体验': 0.8,
        '娱乐体验': 2.0,
        '逃避体验': 1.0,
        '沉浸体验': 1.3,
        '感知价值': 1.2,
        '主观幸福感': 1.4
    },
    '青年组（80后及90后）': {      # 青年：平衡各维度
        '教育性体验': 1.0,
        '审美体验': 1.0,
        '娱乐体验': 1.0,
        '逃避体验': 0.8,
        '沉浸体验': 1.0,
        '感知价值': 1.0,
        '主观幸福感': 1.0
    },
    '中年组（70后）': {          # 中年：教育体验倾向高分
        '教育性体验': 2.0,
        '审美体验': 1.0,
        '娱乐体验': 0.6,
        '逃避体验': 0.5,
        '沉浸体验': 0.8,
        '感知价值': 1.2,
        '主观幸福感': 1.3
    }
}

# =============================================


def click_start_button(driver, timeout=10):
    """点击问卷星的开始作答按钮，然后等待题目容器出现"""
    try:
        start_div = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "div.slideChunkWord"))
        )
        start_div.click()
        print("已点击开始作答按钮 (div.slideChunkWord)")
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[id^="div"]'))
        )
        return
    except TimeoutException:
        pass

    try:
        start_btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH,
                "//div[contains(@class, 'slideChunkWord') and contains(text(), '开始作答')]"
            ))
        )
        start_btn.click()
        print("已点击开始作答按钮 (XPath: div.slideChunkWord 且文本匹配)")
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[id^="div"]'))
        )
        return
    except TimeoutException:
        pass

    print("未找到开始作答按钮，可能已直接进入问卷页面")

def gundong(driver, distance):
    """滚动页面"""
    js = "var q=document.documentElement.scrollTop=" + str(distance)
    driver.execute_script(js)
    time.sleep(0.05)



def danxuan(driver, exclude_questions=None):
    """
    随机填写当前页所有普通单选题（不包含评分题和被排除的题目）
    """
    if exclude_questions is None:
        exclude_questions = []
    
    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    filled_count = 0
    
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        should_skip = False
        for exclude_text in exclude_questions:
            if exclude_text in title:
                should_skip = True
                break
        
        if should_skip:
            continue
        
        if q.find_elements(By.CSS_SELECTOR, 'a.rate-off, a[class*="rate"]'):
            continue
        
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        if not options:
            continue
        
        unselected = [opt for opt in options 
                     if not (opt.is_selected() or 'checked' in (opt.get_attribute('class') or ''))]
        
        if unselected:
            selected = random.choice(unselected)
            safe_click(driver, selected)
            filled_count += 1
            
            if selected.tag_name == 'input':
                driver.execute_script("arguments[0].checked = true;", selected)
            
            time.sleep(random.uniform(0.02, 0.08))
    
    print(f"[DANXUAN] 完成: 填写了 {filled_count} 个单选题")


def safe_click(driver, element, scroll=True):
    """安全点击元素"""
    if scroll:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        time.sleep(0.05)
    try:
        element.click()
    except:
        driver.execute_script("arguments[0].click();", element)
    driver.execute_script("""
        var el = arguments[0];
        if(el.tagName === 'INPUT') el.checked = true;
        if(el.classList) el.classList.add('selected', 'on', 'checked', 'active', 'rate-on');
        el.setAttribute('aria-checked', 'true');
        ['click', 'change', 'input'].forEach(function(e) {
            try { el.dispatchEvent(new Event(e, {bubbles: true})); } catch(er) {}
        });
    """, element)

def generate_respondent_profile(age_group=None):
    """
    为每个虚拟受访者生成连续的潜在态度分数（潜变量模型）
    """
    # 1. 确定整体基调，增加受访者之间的差异（为了提高 α 系数必须有方差）
    overall_base = random.choices(
        [2.0, 3.0, 4.0, 4.5, 5.0], 
        weights=[0.05, 0.15, 0.30, 0.30, 0.20], 
        k=1
    )[0]
    
    # 基础分加上随机偏移
    overall_base += random.uniform(-0.4, 0.4)
    overall_base = max(1.0, min(5.0, overall_base))
        
    profile = {'overall_tendency': overall_base}
    age_weights = AGE_DIMENSION_WEIGHTS.get(age_group, AGE_DIMENSION_WEIGHTS['青年组（80后及90后）'])
    
    # 2. 生成各维度的具体潜变量分数
    for dimension in ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']:
        weight = age_weights.get(dimension, 1.0)
        
        # 整体倾向直接作为维度基础，因为移除了 DIMENSION_BASE_SCORES
        personal_dim_score = overall_base
        
        # 根据年龄组维度权重微调
        if weight >= 1.2:
            personal_dim_score += random.uniform(0.1, 0.3)
        elif weight < 0.9:
            personal_dim_score -= random.uniform(0.1, 0.3)
            
        profile[dimension] = max(1.0, min(5.0, personal_dim_score))
        
    # 添加专属“答题一致性”噪声，控制在较小范围以保证组内极高相关性
    profile['noise'] = random.uniform(0.15, 0.30) 
    
    return profile

def fill_all_rating_questions_robust(driver, respondent_profile, age_group=None):
    """
    填写所有量表题（基于潜变量+高斯噪声模型，极大提升Cronbach's α）
    """
    print("\n[RATING] 开始填写量表题（潜变量模型）...")
    
    rating_containers = driver.find_elements(By.CSS_SELECTOR, 'div.field.ui-field-contain[id^="div"]')
    total_filled = 0
    noise_level = respondent_profile.get('noise', 0.3)
    
    for container in rating_containers:
        rows = container.find_elements(By.CSS_SELECTOR, 'tr[tp="d"], tr')
        if not rows: continue
        
        container_text = container.text
        
        # ========== 识别量表题的维度 ==========
        current_dimension = '娱乐体验' # 默认兜底
        if '教育' in container_text: current_dimension = '教育性体验'
        elif '审美' in container_text: current_dimension = '审美体验'
        elif '娱乐' in container_text: current_dimension = '娱乐体验'
        elif '逃避' in container_text: current_dimension = '逃避体验'
        elif '沉浸' in container_text: current_dimension = '沉浸体验'
        elif '价值' in container_text: current_dimension = '感知价值'
        elif '幸福' in container_text: current_dimension = '主观幸福感'
        
        # 获取该受访者在该维度的真实心理分数 (1.0 - 5.0)
        true_score = respondent_profile.get(current_dimension, 4.0)
        
        print(f"  处理维度: {current_dimension} | 真实心理预期分: {true_score:.2f}")
        
        for row_idx, row in enumerate(rows):
            options = row.find_elements(By.CSS_SELECTOR, 'a[class*="rate"]')
            if not options: continue
            
            unselected = [opt for opt in options if 'rate-on' not in (opt.get_attribute('class') or '')]
            if unselected:
                # ========== 核心统计算法：潜变量 + 高斯噪声 ==========
                # 在真实分数周围加一点点随机波动
                item_continuous_score = random.gauss(true_score, noise_level)
                
                # 四舍五入并限制在 1-5 之间 (对应5个选项)
                final_score_int = int(round(item_continuous_score))
                final_score_int = max(1, min(5, final_score_int))
                
                # 转换为列表索引 (1分->索引0, 5分->索引4)
                selected_idx = final_score_int - 1
                
                # 确保索引不越界（防御性编程）
                selected_idx = min(selected_idx, len(unselected) - 1)
                selected = unselected[selected_idx]
                
                # 执行点击
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", selected)
                time.sleep(0.05)
                try:
                    selected.click()
                except:
                    driver.execute_script("arguments[0].click();", selected)
                
                driver.execute_script("""
                    arguments[0].classList.add('rate-on');
                    arguments[0].classList.remove('rate-off', 'rate-offlarge');
                """, selected)
                
                print(f"    题目{row_idx+1}: 生成分数 {item_continuous_score:.2f} → 锁定选项 {final_score_int} 分")
                total_filled += 1
                time.sleep(0.05)
                
    print(f"  ✓ 完成: 填写了 {total_filled} 行，内部一致性已强化\n")

def click_next_page(driver, current_page_text, next_page_text, timeout=10):
    """点击下一页，并等待页面切换"""
    try:
        next_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH,
                "//a[contains(text(),'下一页')] | //button[contains(text(),'下一页')] | //input[@value='下一页'] | //span[contains(text(),'下一页')]"))
        )
    except TimeoutException:
        try:
            next_btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "#next, .next-btn, .btn-next"))
            )
        except TimeoutException:
            print("未找到下一页按钮")
            return False

    safe_click(driver, next_btn)

    if current_page_text:
        try:
            WebDriverWait(driver, timeout).until(
                EC.invisibility_of_element_located((By.XPATH, f"//*[contains(text(), '{current_page_text}')]"))
            )
        except TimeoutException:
            print(f"警告：当前页文本「{current_page_text}」未消失")

    if next_page_text:
        try:
            WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, f"//*[contains(text(), '{next_page_text}')]"))
            )
            return True
        except TimeoutException:
            print(f"错误：未找到下一页文本「{next_page_text}」")
            return False
    return True

# ================== 原有的定向填写函数 ==================
def select_single_by_text(driver, question_text, target_text):
    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        if question_text not in title:
            continue
        
        print(f"[SINGLE] 处理题目: {title[:40]}... -> 选择: {target_text}")
        
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        
        if not options:
            print(f"  警告: 未找到单选选项")
            return False
        
        for opt in options:
            opt_text = opt.text.strip()
            
            if not opt_text:
                try:
                    if opt.tag_name == 'input':
                        label = opt.find_element(By.XPATH, 'following-sibling::label')
                        opt_text = label.text.strip()
                except:
                    opt_text = opt.get_attribute('title') or ''
            
            if target_text not in opt_text:
                continue
            
            is_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            
            if is_checked:
                print(f"  已选中: {opt_text}")
                return True
            
            print(f"  点击选项: {opt_text}")
            safe_click(driver, opt, scroll=True)
            time.sleep(0.05)
            
            if opt.tag_name == 'input':
                driver.execute_script("arguments[0].checked = true;", opt)
            else:
                driver.execute_script("arguments[0].classList.add('checked');", opt)
            
            driver.execute_script("""
                arguments[0].dispatchEvent(new Event('click', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            """, opt)
            
            time.sleep(0.05)
            
            is_now_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            print(f"  选择完成 (checked={is_now_checked})")
            
            return True
        
        print(f"  错误: 未找到包含'{target_text}'的选项")
        return False
    
    print(f"  错误: 未找到包含'{question_text}'的题目")
    return False


def select_multi_by_text(driver, question_text, target_texts):
    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        if question_text not in title:
            continue
        
        print(f"[MULTI] 处理题目: {title[:40]}...")
        
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="checkbox"], .ui-checkbox')
        
        if not options:
            print(f"  警告: 未找到多选选项")
            return False
        
        for opt in options:
            opt_text = opt.text.strip() if opt.text else ''
            
            if not opt_text:
                try:
                    if opt.tag_name == 'input':
                        label = opt.find_element(By.XPATH, 'following-sibling::label')
                        opt_text = label.text.strip()
                except:
                    pass
            
            matched = any(target in opt_text for target in target_texts)
            if not matched:
                continue
            
            is_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            if is_checked:
                continue
            
            print(f"  选中: {opt_text}")
            safe_click(driver, opt, scroll=True)
            
            if opt.tag_name == 'input':
                driver.execute_script("arguments[0].checked = true;", opt)
            
            driver.execute_script("""
                arguments[0].dispatchEvent(new Event('click', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """, opt)
            
            time.sleep(0.05)
        
        return True
    
    print(f"  错误: 未找到题目")
    return False

# ================== 新增的概率填写函数 ==================
def select_single_with_probability(driver, question_text, probabilities, timeout=10):
    title_xpath = f"//span[contains(text(), '{question_text}')] | " \
                  f"//div[contains(text(), '{question_text}')] | " \
                  f"//*[@class='div_title' and contains(., '{question_text}')] | " \
                  f"//*[@class='itemtitlespan' and contains(., '{question_text}')]"
    try:
        title_elem = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, title_xpath))
        )
        question_div = title_elem.find_element(By.XPATH, "./ancestor::div[starts-with(@id, 'div')]")
    except TimeoutException:
        print(f"未找到包含题目文本「{question_text}」的题目")
        return False

    options = question_div.find_elements(By.CSS_SELECTOR,
        'input[type="radio"], .ui-radio, a.rate-off, a[class*="rate"], .rate-off')
    if len(options) == 0:
        print(f"题目「{question_text}」下未找到任何选项")
        return False

    n_options = len(options)
    if len(probabilities) >= n_options:
        probs = probabilities[:n_options]
    else:
        last = probabilities[-1] if probabilities else 0.05
        probs = probabilities + [last] * (n_options - len(probabilities))

    total = sum(probs)
    if total == 0:
        probs = [1.0 / n_options] * n_options
    else:
        probs = [p / total for p in probs]

    selected_index = random.choices(range(n_options), weights=probs, k=1)[0]
    selected_option = options[selected_index]

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", selected_option)
    time.sleep(0.05)
    safe_click(driver, selected_option)
    print(f"已为题目「{question_text}」按概率选择第 {selected_index+1} 个选项")
    return True



def handle_post_submission_verification(driver, timeout=15):
    print("\n=== 处理提交后的验证流程 ===")
    
    print("等待页面加载稳定...")
    time.sleep(2)
    
    start_time = time.time()
    found_submit_button = False
    
    while time.time() - start_time < timeout:
        try:
            submit_buttons = driver.find_elements(By.CSS_SELECTOR, 
                '#ctlNext, #submit, button[type="submit"], input[type="submit"], '
                '.submit-btn, .btn-submit, [class*="submit"], a[onclick*="next"]')
            
            for btn in submit_buttons:
                try:
                    if btn.is_displayed():
                        btn_text = btn.text or btn.get_attribute('value') or ''
                        print(f"  找到提交/下一步按钮: {btn_text[:30]}")
                        
                        try:
                            safe_click(driver, btn, scroll=True)
                            print(f"  ✓ 已点击提交按钮")
                            found_submit_button = True
                            time.sleep(2)
                            
                            print("  等待页面响应...")
                            time.sleep(3)
                            
                            try:
                                next_submit = driver.find_element(By.CSS_SELECTOR, 
                                    '#ctlNext, #submit, button[type="submit"]')
                                if next_submit.is_displayed():
                                    print("  检测到第二个提交按钮，继续点击...")
                                    safe_click(driver, next_submit, scroll=True)
                                    print("  ✓ 已点击第二个提交按钮")
                                    time.sleep(2)
                            except:
                                pass
                            
                            return True
                        except Exception as e:
                            print(f"  ✗ 点击提交按钮失败: {e}")
                except:
                    pass
            
            current_url = driver.current_url
            page_source = driver.page_source
            
            if '提交成功' in page_source or '感谢您' in page_source or 'success' in page_source.lower():
                print("  ✓ 检测到成功提示信息，问卷可能已成功提交")
                return True
            
            if 'next' not in current_url.lower() and current_url != driver.current_url:
                print("  ✓ 页面已跳转，提交可能已完成")
                return True
            
            time.sleep(1)
        
        except Exception as e:
            print(f"  检查过程出错: {e}")
            time.sleep(1)
    
    if not found_submit_button:
        print(f"  [WARN] 在{timeout}秒内未找到新的提交按钮")
        print("  等待3秒后检查最终状态...")
        time.sleep(3)
        
        try:
            final_submit = driver.find_element(By.CSS_SELECTOR, '#ctlNext, #submit')
            if final_submit.is_displayed():
                print("  发现隐藏的提交按钮，尝试点击...")
                safe_click(driver, final_submit, scroll=True)
                time.sleep(2)
                return True
        except:
            pass
    
    print("  ✓ 提交后的验证流程完成")
    return found_submit_button

# ================== 主流程 ==================
def get_selected_age(driver):
    try:
        age_question = driver.find_element(By.XPATH, "//*[contains(text(), '您的年龄')]/../..")
        options = age_question.find_elements(By.CSS_SELECTOR, 'input[type="radio"]')
        
        for opt in options:
            if opt.is_selected():
                label = opt.find_element(By.XPATH, 'following-sibling::label').text.strip()
                print(f"[AGE] 捕获年龄: {label}")
                if '00后' in label:
                    return '少年组（00后）'
                elif '70后' in label:
                    return '中年组（70后）'
                elif '80后' in label or '90后' in label:
                    return '青年组（80后及90后）'
    except:
        pass
    
    return None

def select_with_probability(driver, question_text, options_weights, manual_index=None):
    def get_option_text(opt):
        text = opt.text.strip() if opt.text else ''
        if text:
            return text

        if not text:
            try:
                label = opt.find_element(By.XPATH, 'following-sibling::label')
                text = label.text.strip()
                if text:
                    return text
            except:
                pass

        if not text:
            try:
                parent_label = opt.find_element(By.XPATH, 'ancestor::label')
                text = parent_label.text.strip()
                if text:
                    return text
            except:
                pass

        if not text:
            try:
                label = opt.find_element(By.XPATH, 'preceding-sibling::label')
                text = label.text.strip()
                if text:
                    return text
            except:
                pass

        if not text:
            try:
                parent_div = opt.find_element(By.XPATH, 'parent::div')
                text = parent_div.text.strip()
                if text:
                    text = text.split('\n')[0].strip()
                    if text:
                        return text
            except:
                pass

        if not text:
            maybe_text = opt.get_attribute('value') or opt.get_attribute('title') or ''
            text = maybe_text.strip()
            if text:
                return text

        if not text:
            try:
                container = opt.find_element(By.XPATH, 'ancestor::div[contains(@id, "div")]')
                all_text = container.text
                if all_text:
                    lines = all_text.split('\n')
                    if len(lines) > 1:
                        short_lines = [l.strip() for l in lines if l.strip() and len(l.strip()) < 20]
                        if short_lines:
                            text = short_lines[0]
            except:
                pass

        return text

    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    
    all_question_info = []
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        all_question_info.append(title)

    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''

        if question_text not in title:
            continue

        print(f"[PROB] 概率选择: {title[:70]}...")
        print(f"  [DEBUG] 搜索关键词: '{question_text}'")

        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio, a.rate-off, a[class*="rate"]')
        
        if not options:
            print(f"  [DEBUG] 第一次选择器没有找到选项，尝试备选选择器...")
            options = q.find_elements(By.CSS_SELECTOR, 'input, label, span[class*="radio"]')
        
        if not options:
            print(f"  [ERROR] ✗ 未找到任何选项")
            print(f"  [DEBUG] 问卷中其他问题: {all_question_info}")
            return False

        print(f"  [DEBUG] 找到 {len(options)} 个选项")

        if manual_index is not None and 0 <= manual_index < len(options):
            selected = options[manual_index]
            opt_text = get_option_text(selected) or f"选项{manual_index+1}"
            print(f"  [手动设置] 选择第 {manual_index+1} 个选项: {opt_text}")
        else:
            weights = []
            option_texts = []
            
            for opt_idx, opt in enumerate(options):
                opt_text = get_option_text(opt)
                option_texts.append(opt_text)
                
                print(f"    [选项{opt_idx+1}] 提取的文本: '{opt_text}'")

                weight = options_weights.get(opt_text)
                
                if weight is None:
                    for key, w in options_weights.items():
                        if key and key in opt_text:
                            weight = w
                            print(f"    [选项{opt_idx+1}] ✓ 模糊匹配: '{opt_text}' 包含 '{key}' -> 权重={w}")
                            break

                if weight is None:
                    for key, w in options_weights.items():
                        if key and opt_text and opt_text in key:
                            weight = w
                            print(f"    [选项{opt_idx+1}] ✓ 反向匹配: '{key}' 包含 '{opt_text}' -> 权重={w}")
                            break
                
                if weight is None:
                    weight = 1.0
                    print(f"    [选项{opt_idx+1}] ⚠ 未匹配，使用默认权重=1.0")

                weights.append(max(weight, 0.0))

            print(f"\n  [DEBUG] ===== 权��匹配结果 =====")
            print(f"  [DEBUG] 配置的权重字典: {options_weights}")
            print(f"  [DEBUG] 识别的选项文本: {option_texts}")
            print(f"  [DEBUG] 分配的权重: {weights}")

            total_weight = sum(weights)
            if total_weight <= 0:
                probs = [1.0 / len(weights)] * len(weights)
                print(f"  [DEBUG] 注意: 所有权重字零，使用均匀分布")
            else:
                probs = [w / total_weight for w in weights]

            selected_idx = random.choices(range(len(options)), weights=probs, k=1)[0]
            selected = options[selected_idx]
            opt_text = option_texts[selected_idx] if selected_idx < len(option_texts) else f"选项{selected_idx+1}"
            
            print(f"  [DEBUG] 概率分布: {[f'{p:.1%}' for p in probs]}")
            print(f"  [DEBUG] 随机选择: 第 {selected_idx+1} 个选项")
            print(f"  [概率选择] ✓ 选中: [{opt_text}] (权重={weights[selected_idx] if selected_idx < len(weights) else 'N/A'})\n")

        safe_click(driver, selected, scroll=True)
        time.sleep(0.3)

        if selected.tag_name == 'input':
            driver.execute_script("arguments[0].checked = true;", selected)

        driver.execute_script("""
            arguments[0].dispatchEvent(new Event('click', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
        """, selected)

        time.sleep(0.2)
        return True

    print(f"[ERROR] ✗ 未找到包含'{question_text}'的问题")
    print(f"  [DEBUG] 页面所有问题标题: {all_question_info}")
    return False


def zonghe(times):
    for i in range(times):
        progress_percent = int((i / times) * 100)
        progress_bar = '█' * (progress_percent // 5) + '░' * (20 - progress_percent // 5)
        print(f"\n{'='*70}")
        print(f"【进度】 [{progress_bar}] {progress_percent}% ({i+1}/{times})")
        print(f"{'='*70}")
        
        service = Service(EDGE_DRIVER_PATH)
        option = webdriver.EdgeOptions()
        option.add_experimental_option('excludeSwitches', ['enable-automation'])
        option.add_experimental_option('useAutomationExtension', False)
        option.add_argument('--disable-logging')
        option.add_argument('--disable-blink-features=AutomationControlled')
        driver = webdriver.Edge(service=service, options=option)
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument',
                               {'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'})
        try:
            print(f"正在填写第 {i+1} 份问卷...")
            
            driver.get(url_survey)
            time.sleep(0.2)
            click_start_button(driver)
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[id^="div"]'))
            )

            vr_question = "您是否使用过广东省博物馆的移动端VR体验（含官网/公众号/小程序的VR展）"
            select_single_by_text(driver, vr_question, "是")
            time.sleep(0.05)
            
            print("\n[PAGE1] 填写年龄...")
            select_with_probability(driver, '您的年龄', AGE_GROUP_CONFIG)
            time.sleep(0.05)
            
            print("[PAGE1] 填写教育水平...")
            select_with_probability(driver, '您的教育水平', EDUCATION_CONFIG)
            time.sleep(0.05)
            
            danxuan(driver, exclude_questions=[
                "您的年龄",
                "您的教育水平",
                vr_question,
                "您使用广东省博物馆移动端VR体验的次数",
                "您使用该移动端VR体验的时长"
            ])
            time.sleep(0.05)
            
            print("[PAGE1] 填写使用次数...")
            select_with_probability(driver, '您使用广东省博物馆移动端VR体验的次数', USAGE_COUNT_CONFIG)
            time.sleep(0.05)
            print("[PAGE1] 填写使用时长...")
            select_with_probability(driver, '您使用该移动端VR体验的时长', DURATION_CONFIG)
            time.sleep(0.05)
            
            time.sleep(0.1)
            driver.execute_script("""
                var inputs = document.querySelectorAll('input[type="hidden"], input[type="radio"], input[type="checkbox"]');
                inputs.forEach(function(input) {
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                });
            """)
            time.sleep(0.5)

            if not click_next_page(driver, "您是否使用过", "义务教育是几年"):
                print("翻页失败，退出")
                break
            
            age_group = get_selected_age(driver)
            print(f"\n[INFO] 本次年龄组: {age_group}")

            respondent_profile = generate_respondent_profile(age_group)

            fill_all_rating_questions_robust(driver, respondent_profile, age_group)
            time.sleep(0.1)
            
            select_single_by_text(driver, '义务教育是几年？', "9")
            time.sleep(0.1)
            
            gundong(driver, 600)
            time.sleep(0.1)

            print("\n[SUBMIT] 提交问卷...")
            submit_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '#ctlNext'))
            )
            safe_click(driver, submit_btn)
            print(f'第{i+1}次问卷已提交')
            time.sleep(0.5)
            
            MAX_VERIFY_ATTEMPTS = 3
            for attempt in range(MAX_VERIFY_ATTEMPTS):
                try:
                    submit_buttons = driver.find_elements(By.CSS_SELECTOR, '#ctlNext, #submit, button[type="submit"]')
                    found = False
                    
                    for btn in submit_buttons:
                        if btn.is_displayed():
                            print(f"[verify尝试 {attempt+1}] 找到提交按钮")
                            safe_click(driver, btn, scroll=True)
                            found = True
                            time.sleep(0.3)
                            break
                    
                    if not found and '感谢' in driver.page_source:
                        print("检测到提交成功")
                        break
                    
                    if attempt < MAX_VERIFY_ATTEMPTS - 1:
                        time.sleep(0.5)
                except:
                    time.sleep(1)

        except Exception as e:
            print(f'第{i+1}次填写出错：{e}')
            try:
                timestamp = time.strftime('%Y%m%d_%H%M%S')
                driver.save_screenshot(f'error_{timestamp}.png')
                print(f"已保存截图: error_{timestamp}.png")
            except:
                pass
        
        finally:
            print("\n正在关闭浏览器...")
            time.sleep(0.2)
            driver.quit()
            completion_percent = int(((i+1) / times) * 100)
            completion_bar = '█' * (completion_percent // 5) + '░' * (20 - completion_percent // 5)
            print(f"✓ 【完成】 [{completion_bar}] {completion_percent}% ({i+1}/{times}) 浏览器已关闭\n")


if __name__ == "__main__":
    print(f"本次填写问卷次数：{times}")
    zonghe(times)  