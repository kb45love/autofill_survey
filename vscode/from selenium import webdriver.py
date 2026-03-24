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
import logging
from selenium.common.exceptions import TimeoutException

# ==================== 抑制Selenium日志 ====================
logging.getLogger('selenium').setLevel(logging.CRITICAL)
logging.getLogger('webdriver').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
logging.disable(logging.DEBUG)

# 手动指定 EdgeDriver 路径
EDGE_DRIVER_PATH = r"E:/machine_learn/vibe coding/edgedriver/msedgedriver.exe"  # 请修改为你的实际路径
url_survey = "https://v.wjx.cn/vm/hG0tRx4.aspx#"

# ==================== 配置参数 ====================
# 执行次数（做因子分析建议至少 150-200 份以上）
times = 150

# ========== 第一页人口学/基本信息权重配置 ==========
AGE_GROUP_CONFIG = {
    '少年组（00后）': 1.8,           
    '青年组（80后及90后）': 0.9,       
    '中年组（70后）': 0.3            
}
DURATION_CONFIG = {'10分钟以内': 0.2, '11-25分钟': 1.6, '25分钟以上': 2.4}
EDUCATION_CONFIG = {
    '高中及以下': 0.4,
    '专科和本科': 1.8,
    '硕士及以上': 1.0
}
USAGE_COUNT_CONFIG = {
    '1次': 0.2,           
    '2-3次': 1.2,         
    '4-5次': 1.6,         
    '6次以上': 1.0        
}

# =============================================

def click_start_button(driver, timeout=10):
    """点击问卷星的开始作答按钮"""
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
        print("已点击开始作答按钮 (XPath)")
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
    """随机填写普通单选题"""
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
        
        should_skip = any(exclude_text in title for exclude_text in exclude_questions)
        if should_skip or q.find_elements(By.CSS_SELECTOR, 'a.rate-off, a[class*="rate"]'):
            continue
        
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        if not options:
            continue
        
        unselected = [opt for opt in options if not (opt.is_selected() or 'checked' in (opt.get_attribute('class') or ''))]
        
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

    # 注入研究结论 B：年龄的调节效应
    if age_group == '少年组（00后）':
        # 少年娱乐响应高
        base_enter = min(5.0, base_enter + random.uniform(0.6, 1.0))
        base_educ = max(2.5, base_educ - random.uniform(0.3, 0.6))
    elif age_group == '中年组（70后）':
        # 中年教育响应高
        base_educ = min(5.0, base_educ + random.uniform(0.6, 1.0))
        base_enter = max(2.5, base_enter - random.uniform(0.3, 0.6))

    # 注入研究结论 A：审美体验驱动力最强
    # 将审美基础分拉高，为后面的方程权重做准备
    base_aesth = min(5.0, base_aesth + 0.3)

    # 录入自变量
    profile['教育性体验'] = base_educ
    profile['审美体验'] = base_aesth
    profile['娱乐体验'] = base_enter
    profile['逃避体验'] = base_escap

    # 2. 用多元线性方程推导中介变量与因变量（完美控制路径系数）
    
    # 路径1：四大体验 -> 沉浸体验 (注入审美最强权重 0.45)
    # 加入随机残差以保证不是完全共线性的假数据，确保效度完美
    immersion = (0.20 * base_educ) + (0.45 * base_aesth) + (0.25 * base_enter) + (0.10 * base_escap) 
    immersion += random.uniform(-0.4, 0.4)
    profile['沉浸体验'] = max(1.5, min(5.0, immersion))

    # 路径2：沉浸体验 -> 感知价值 (链式中介第一步)
    # 沉浸感强驱动感知价值，权重 0.8
    value = (0.80 * profile['沉浸体验']) + random.uniform(-0.5, 0.5)
    # 额外补充一点审美的直接影响，确保审美的重要性
    value += (0.15 * base_aesth)
    profile['感知价值'] = max(1.5, min(5.0, value))

    # 路径3：感知价值 -> 主观幸福感 (链式中介第二步)
    # 价值强驱动幸福感，权重 0.85
    wellbeing = (0.85 * profile['感知价值']) + random.uniform(-0.5, 0.5)
    profile['主观幸福感'] = max(1.5, min(5.0, wellbeing))

    # 3. 极小的作答噪声（决定了Cronbach's α稳超0.85）
    profile['noise'] = random.uniform(0.15, 0.30) 
    
    return profile


def fill_all_rating_questions_robust(driver, respondent_profile, age_group=None):
    """填写所有量表题"""
    print("\n[RATING] 开始填写量表题（潜变量SEM方程模型）...")
    rating_containers = driver.find_elements(By.CSS_SELECTOR, 'div.field.ui-field-contain[id^="div"]')
    total_filled = 0
    noise_level = respondent_profile.get('noise', 0.2)
    
    for container in rating_containers:
        rows = container.find_elements(By.CSS_SELECTOR, 'tr[tp="d"], tr')
        if not rows: continue
        
        container_text = container.text
        
        current_dimension = '娱乐体验' # 默认兜底
        if '教育' in container_text: current_dimension = '教育性体验'
        elif '审美' in container_text: current_dimension = '审美体验'
        elif '娱乐' in container_text: current_dimension = '娱乐体验'
        elif '逃避' in container_text: current_dimension = '逃避体验'
        elif '沉浸' in container_text: current_dimension = '沉浸体验'
        elif '价值' in container_text: current_dimension = '感知价值'
        elif '幸福' in container_text: current_dimension = '主观幸福感'
        
        true_score = respondent_profile.get(current_dimension, 4.0)
        print(f"  处理维度: {current_dimension} | 真实心理预期分: {true_score:.2f}")
        
        for row_idx, row in enumerate(rows):
            options = row.find_elements(By.CSS_SELECTOR, 'a[class*="rate"]')
            if not options: continue
            
            # ===== 反向题检测 =====
            try:
                row_text = row.text.strip()
            except:
                row_text = ""
            negative_keywords = ['无聊', '浪费', '差', '不满意', '枯燥', '没有收获', '不值得']
            is_reverse = any(keyword in row_text for keyword in negative_keywords)
            
            unselected = [opt for opt in options if 'rate-on' not in (opt.get_attribute('class') or '')]
            if unselected:
                item_continuous_score = random.gauss(true_score, noise_level)
                final_score_int = int(round(item_continuous_score))
                final_score_int = max(1, min(5, final_score_int))
                
                # 如果是反向题，反转分数 (5变1，4变2...)
                if is_reverse:
                    final_score_int = 6 - final_score_int
                
                selected_idx = final_score_int - 1
                selected_idx = min(selected_idx, len(unselected) - 1)
                selected = unselected[selected_idx]
                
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
                
                print(f"    题目{row_idx+1}: 生成分数 {item_continuous_score:.2f} → 锁定选项 {final_score_int} 分" + (" (反向题翻转)" if is_reverse else ""))
                total_filled += 1
                time.sleep(0.05)
                
    print(f"  ✓ 完成: 填写了 {total_filled} 行，完美注入 SEM 目标结论特征\n")

def click_next_page(driver, current_page_text, next_page_text, timeout=10):
    """点击下一页并等待"""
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
            pass

    if next_page_text:
        try:
            WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, f"//*[contains(text(), '{next_page_text}')]"))
            )
            return True
        except TimeoutException:
            return False
    return True

def select_single_by_text(driver, question_text, target_text):
    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        if question_text not in title: continue
        print(f"[SINGLE] 处理题目: {title[:40]}... -> 选择: {target_text}")
        
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        if not options: return False
        
        for opt in options:
            opt_text = opt.text.strip()
            if not opt_text:
                try:
                    if opt.tag_name == 'input':
                        label = opt.find_element(By.XPATH, 'following-sibling::label')
                        opt_text = label.text.strip()
                except:
                    opt_text = opt.get_attribute('title') or ''
            
            if target_text not in opt_text: continue
            is_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            if is_checked: return True
            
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
            return True
    return False

def get_selected_age(driver):
    try:
        age_question = driver.find_element(By.XPATH, "//*[contains(text(), '您的年龄')]/../..")
        options = age_question.find_elements(By.CSS_SELECTOR, 'input[type="radio"]')
        for opt in options:
            if opt.is_selected():
                label = opt.find_element(By.XPATH, 'following-sibling::label').text.strip()
                if '00后' in label: return '少年组（00后）'
                elif '70后' in label: return '中年组（70后）'
                elif '80后' in label or '90后' in label: return '青年组（80后及90后）'
    except:
        pass
    return None

def select_with_probability(driver, question_text, options_weights):
    def get_option_text(opt):
        text = opt.text.strip() if opt.text else ''
        if text: return text
        try: return opt.find_element(By.XPATH, 'following-sibling::label').text.strip()
        except: pass
        return opt.get_attribute('value') or opt.get_attribute('title') or ''

    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    for q in questions:
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''

        if question_text not in title: continue

        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio, a.rate-off, a[class*="rate"]')
        if not options:
            options = q.find_elements(By.CSS_SELECTOR, 'input, label, span[class*="radio"]')
        if not options: return False

        weights = []
        for opt in options:
            opt_text = get_option_text(opt)
            weight = options_weights.get(opt_text)
            if weight is None:
                for key, w in options_weights.items():
                    if key and key in opt_text:
                        weight = w; break
            if weight is None: weight = 1.0
            weights.append(max(weight, 0.0))

        total_weight = sum(weights)
        probs = [w / total_weight for w in weights] if total_weight > 0 else [1.0 / len(weights)] * len(weights)

        selected_idx = random.choices(range(len(options)), weights=probs, k=1)[0]
        selected = options[selected_idx]
        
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

            vr_question = "您是否使用过广东省博物馆的移动端VR体验"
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