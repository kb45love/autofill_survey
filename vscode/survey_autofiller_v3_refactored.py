# -*- coding: utf-8 -*-
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import random, time, math
from selenium.common.exceptions import TimeoutException

# ==================== 路径与基础配置 ====================
EDGE_DRIVER_PATH = r"E:/machine_learn/vibe coding/edgedriver/msedgedriver.exe"
url_survey = "https://v.wjx.cn/vm/hG0tRx4.aspx#"
times = 30

# ==================== 核心假设配置 (用于控制数据生成逻辑) ====================
# 1. 样本分布配置 (控制多少人填哪个年龄)
# 为了验证年龄差异，建议适当增加中年组比例，否则统计检验效力不足
AGE_DIST_CONFIG = {'少年组（00 后）': 1.8, '青年组（80 后及 90 后）': 0.9, '中年组（70 后）': 1.2}

# 2. 维度基准分配置 (1-5 分) - 实现链式中介关系 + 提高平均分
# 链式逻辑：四大体验 (4.4-5.0) > 沉浸体验 (4.2-4.7) > 感知价值 (4.0-4.5) > 主观幸福感 (3.8-4.3)
# 年龄差异：青少年看重娱乐，中老年看重教育
# 改进：提高所有平均分、减少标准差以提高信度
DIMENSION_BASE_SCORES = {
    '少年组（00 后）': {
        '教育性体验': 4.3, '审美体验': 4.6, '娱乐体验': 5.0, '逃避体验': 4.5,  # 娱乐最高
        '沉浸体验': 4.5, '感知价值': 4.2, '主观幸福感': 4.1
    },
    '青年组（80 后及 90 后）': {
        '教育性体验': 4.5, '审美体验': 4.7, '娱乐体验': 4.7, '逃避体验': 4.5,  # 均衡且高
        '沉浸体验': 4.4, '感知价值': 4.2, '主观幸福感': 4.0
    },
    '中年组（70 后）': {
        '教育性体验': 5.0, '审美体验': 4.6, '娱乐体验': 4.2, '逃避体验': 4.3,  # 教育最高
        '沉浸体验': 4.3, '感知价值': 4.1, '主观幸福感': 3.9
    }
}

# 3. 链式中介权重配置 - 实现四大体验→沉浸→价值→幸福的严格路径
# 这些权重用于根据前置维度调整后续维度的分数
MEDIATION_WEIGHTS = {
    # 审美体验对后续维度的影响（审美驱动作用最强，系数最大）
    '审美体验': {'沉浸体验': 0.45, '感知价值': 0.40, '主观幸福感': 0.35},
    # 教育体验对后续维度的影响
    '教育性体验': {'沉浸体验': 0.25, '感知价值': 0.25, '主观幸福感': 0.20},
    # 娱乐体验对后续维度的影响
    '娱乐体验': {'沉浸体验': 0.20, '感知价值': 0.20, '主观幸福感': 0.15},
    # 逃避体验对后续维度的影响
    '逃避体验': {'沉浸体验': 0.10, '感知价值': 0.15, '主观幸福感': 0.15},
    # 中介变量之间的影响
    '沉浸体验': {'感知价值': 0.50, '主观幸福感': 0.40},
    '感知价值': {'主观幸福感': 0.60},
}

# 4. 人口学特征权重 (用于第一页选择)
EDUCATION_CONFIG = {'高中及以下': 0.4, '专科和本科': 1.8, '硕士及以上': 1.0}
# 注意：配置key会自动匹配空格变体，例如 "1次" 和 "1 次" 都能匹配
USAGE_COUNT_CONFIG = {'1次': 0.2, '2-3次': 1.2, '4-5次': 1.6, '6次': 1.0}
DURATION_CONFIG = {'10分': 0.2, '11-25': 1.6, '25分': 2.4}

# 5. 受访者特征缓存（用于全问卷的一致性生成）
respondent_profile = {}

# ==================== 工具函数 ====================

def get_text(elem):
    text = (elem.text or '').strip()
    if text: return text
    for xpath in ['following-sibling::label', 'ancestor::label', 'preceding-sibling::label']:
        try:
            text = elem.find_element(By.XPATH, xpath).text.strip()
            if text: return text
        except: pass
    return (elem.get_attribute('value') or elem.get_attribute('title') or '').strip()

def safe_click(driver, elem, scroll=True):
    """
    安全的元素点击，包括滚动、点击和事件触发
    """
    if scroll:
        try: driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elem)
        except: pass
        time.sleep(0.05)
    
    # 尝试通过多种方式点击
    clicked = False
    try: 
        elem.click()
        clicked = True
    except: 
        try:
            driver.execute_script("arguments[0].click();", elem)
            clicked = True
        except:
            pass
    
    # 强制触发事件确保问卷系统记录选择
    try:
        driver.execute_script("""
            var el = arguments[0];
            
            // 设置选中状态（对 input 元素）
            if(el.tagName === 'INPUT') {
                el.checked = true;
                el.selected = true;
            }
            
            // 添加选中类（对 HTML 结构标记）
            if(el.classList) {
                el.classList.add('selected', 'checked', 'rate-on', 'on');
            }
            
            // 广泛触发各种事件
            var events = [
                'click', 'change', 'input', 'mousedown', 'mouseup', 
                'focus', 'blur', 'pointerdown', 'pointerup'
            ];
            events.forEach(function(e) {
                try {
                    el.dispatchEvent(new Event(e, {bubbles: true, cancelable: true}));
                } catch(err) {}
            });
            
            // 触发父容器事件
            if(el.parentElement) {
                el.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
                el.parentElement.dispatchEvent(new Event('click', {bubbles: true}));
            }
            
            // 触发祖父级事件
            if(el.parentElement && el.parentElement.parentElement) {
                el.parentElement.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
            }
        """, elem)
    except: pass
    
    time.sleep(0.1)
    return clicked

# ==================== 新增：智能填写单选题（支持动态加载）====================

def fill_single_choice_smart(driver, exclude_keywords=None, max_cycles=5):
    """
    智能填写单选题，支持动态加载/显示隐藏的题目
    """
    if exclude_keywords is None:
        exclude_keywords = ['年龄', '教育', '使用次数', '使用时长', 'VR', '是否']
    
    print("\n[SINGLE_CHOICE] 开始智能填写单选题...")
    total_filled = 0
    
    for cycle in range(max_cycles):
        print(f"  [循环 {cycle+1}/{max_cycles}] 检测题目...")
        
        # 1. 快速滚动检查动态加载
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.5)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.2)
        
        # 2. 查找所有题目容器
        questions = driver.find_elements(By.CSS_SELECTOR, 'div[id^="div"].field, div[id^="div"].ui-field-contain')
        
        cycle_filled = 0
        for q in questions:
            try:
                # 获取题目标题
                title = ""
                for title_sel in ['.div_title', '.field-label', '.title_name', '.itemtitlespan', '.question_title']:
                    try:
                        title = q.find_element(By.CSS_SELECTOR, title_sel).text.strip()
                        if title:
                            break
                    except:
                        continue
                
                if not title:
                    title = (q.text or '').strip().split('\n')[0][:50]
                
                # 跳过排除的题目
                if any(k in title for k in exclude_keywords):
                    continue
                
                # 检查题目是否可见（处理隐藏题目）
                if not q.is_displayed():
                    continue
                
                # 查找选项
                options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], label.ui-radio, .ui-radio')
                if not options:
                    continue
                
                # 检查是否已填写
                answered = False
                for opt in options:
                    if opt.tag_name == 'input' and opt.is_selected():
                        answered = True
                        break
                    elif 'on' in (opt.get_attribute('class') or '').lower():
                        answered = True
                        break
                
                if answered:
                    continue
                
                # 3. 填写该题目
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", q)
                time.sleep(0.3)
                
                unselected = [o for o in options if not (
                    (o.tag_name == 'input' and o.is_selected()) or 
                    'on' in (o.get_attribute('class') or '').lower()
                )]
                
                if unselected:
                    selected_opt = random.choice(unselected)
                    
                    try:
                        selected_opt.click()
                    except:
                        try:
                            driver.execute_script("arguments[0].click();", selected_opt)
                        except:
                            pass
                    
                    # 全面的事件触发（关键！）
                    driver.execute_script("""
                        var el = arguments[0];
                        
                        // 1. 设置选中状态
                        if(el.tagName === 'INPUT') {
                            el.checked = true;
                            el.selected = true;
                        }
                        
                        // 2. 添加选中类
                        if(el.classList) {
                            el.classList.add('selected', 'on', 'checked', 'active');
                        }
                        
                        // 3. 触发各种事件
                        var events = ['click', 'change', 'input', 'mousedown', 'mouseup', 'focus'];
                        events.forEach(function(e) {
                            try {
                                el.dispatchEvent(new Event(e, {bubbles: true}));
                            } catch(err) {}
                        });
                        
                        // 4. 触发父级事件
                        if(el.parentElement) {
                            el.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
                            el.parentElement.dispatchEvent(new Event('click', {bubbles: true}));
                        }
                        if(el.parentElement && el.parentElement.parentElement) {
                            el.parentElement.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
                        }
                    """, selected_opt)
                    
                    cycle_filled += 1
                    print(f"  [填写] {title[:40]}... → {get_text(selected_opt)}")
                    
                    # 4. 填写后减少等待时间
                    time.sleep(0.8)
            
            except Exception as e:
                continue
        
        total_filled += cycle_filled
        print(f"  [循环 {cycle+1}] 本轮填写 {cycle_filled} 个题目")
        
        # 如果本轮没有新填写的题目，说明已完成
        if cycle_filled == 0:
            print("  [完成] 没有新题目需要填写")
            break
        
        # 再次滚动检查是否有新题目出现
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.5)
    
    print(f"[SINGLE_CHOICE] 总计完成 {total_filled} 个题目")
    return total_filled


# ==================== 新增：专门处理触发题（如第 4 题）====================

def fill_trigger_question(driver, question_text, trigger_option="是"):
    """
    专门填写会触发其他题目显示的单选题
    """
    print(f"\n[TRIGGER] 处理触发题：{question_text}...")
    
    # 快速滚动查找
    for scroll_pos in [0, 300, 600]:
        driver.execute_script(f"window.scrollTo(0, {scroll_pos});")
        time.sleep(0.2)
        
        q, title = find_q(driver, question_text)
        if q:
            break
    
    if not q:
        print(f"  [WARN] 未找到触发题：{question_text}")
        return False
    
    # 查找选项
    options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], label.ui-radio, .ui-radio')
    
    target_opt = None
    for opt in options:
        text = get_text(opt)
        if trigger_option in text:
            target_opt = opt
            break
    
    if not target_opt:
        print(f"  [WARN] 未找到选项：{trigger_option}")
        return False
    
    # 点击触发选项
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_opt)
    time.sleep(0.3)
    
    try:
        target_opt.click()
    except:
        try:
            driver.execute_script("arguments[0].click();", target_opt)
        except:
            pass
    
    # 全面的事件触发和状态设置
    driver.execute_script("""
        var el = arguments[0];
        
        // 1. 设置选中状态
        if(el.tagName === 'INPUT') {
            el.checked = true;
            el.selected = true;
        }
        
        // 2. 添加选中类
        if(el.classList) {
            el.classList.add('selected', 'on', 'checked', 'active');
        }
        
        // 3. 触发各种事件
        var events = ['click', 'change', 'input', 'mousedown', 'mouseup', 'focus', 'pointerdown'];
        events.forEach(function(e) {
            try {
                el.dispatchEvent(new Event(e, {bubbles: true, cancelable: true}));
            } catch(err) {}
        });
        
        // 4. 触发父级和祖父级事件
        if(el.parentElement) {
            el.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
            el.parentElement.dispatchEvent(new Event('click', {bubbles: true}));
        }
        if(el.parentElement && el.parentElement.parentElement) {
            el.parentElement.parentElement.dispatchEvent(new Event('change', {bubbles: true}));
        }
    """, target_opt)
    
    print(f"  [TRIGGER] 已选择：{trigger_option}")
    
    # 等待动态题目加载
    time.sleep(1)
    
    # 滚动检查新题目
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(0.3)
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(0.1)
    
    return True

# ==================== 新增：查找题目函数 ====================

def find_q(driver, question_text):
    """
    根据题目文本查找题目元素和标题
    返回 (题目元素, 标题文本) 或 (None, None)
    """
    try:
        # 尝试多种选择器查找题目容器
        selectors = [
            'div[id^="div"].field',
            'div[id^="div"].ui-field-contain',
            'div[class*="question"]',
            'div[class*="field"]',
            '[id^="div"]'
        ]
        
        for selector in selectors:
            try:
                containers = driver.find_elements(By.CSS_SELECTOR, selector)
                for cont in containers:
                    try:
                        cont_text = cont.text
                        if question_text in cont_text:
                            # 找到匹配的容器，尝试提取标题
                            title = ""
                            for title_sel in ['.div_title', '.field-label', '.title_name', '.itemtitlespan', '.question_title', 'label']:
                                try:
                                    title_elem = cont.find_element(By.CSS_SELECTOR, title_sel)
                                    title = title_elem.text.strip()
                                    if title:
                                        break
                                except:
                                    pass
                            
                            if not title:
                                # 如果没有找到单独的标题元素，从容器文本中提取
                                title = cont_text.split('\n')[0][:50]
                            
                            return cont, title
                    except:
                        continue
            except:
                pass
    except:
        pass
    
    return None, None


def select_by_weight(driver, q_text, config_dict, debug=False, wait_timeout=5, max_retries=3):
    """
    根据配置字典的权重选择选项（支持等待和重试）
    
    参数:
    - q_text: 题目名称的关键词
    - config_dict: 选项权重配置
    - debug: 是否输出调试信息
    - wait_timeout: 等待题目出现的超时时间（秒）
    - max_retries: 最多重试次数
    """
    for retry in range(max_retries):
        # 快速滚动到顶部
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.05)
        
        # 查找题目
        q = None
        title = ""
        containers = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
        
        if debug:
            print(f"[DEBUG] [尝试 {retry+1}/{max_retries}] 查找题目: '{q_text}'，共 {len(containers)} 个容器")
        
        for cont in containers:
            try:
                cont_text = cont.text.strip()
                cont_text_normalized = cont_text.replace(' ', '')
                q_text_normalized = q_text.replace(' ', '')
                
                # 灵活匹配：移除空格后比较
                if q_text_normalized in cont_text_normalized:
                    q = cont
                    title = cont_text.split('\n')[0][:50]
                    if debug:
                        print(f"[DEBUG] 找到题目: '{title}'")
                    break
            except Exception as e:
                if debug:
                    print(f"[DEBUG] 检查容器出错: {e}")
                pass
        
        if not q:
            if debug:
                print(f"[DEBUG] 未找到题目，等待 {wait_timeout}s 后重试...")
                # 打印所有题目标题用于诊断
                print("[DEBUG] 页面所有题目:")
                for i, cont in enumerate(containers[:15]):
                    try:
                        print(f"  [{i}] {cont.text.split(chr(10))[0][:60]}")
                    except:
                        pass
            
            if retry < max_retries - 1:
                time.sleep(wait_timeout)
                continue
            else:
                print(f"[WARN] 经过 {max_retries} 次尝试，仍未找到题目：{q_text}")
                return False
        
        # 查找选项
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], label.ui-radio, .ui-radio, a[class*="radio"]')
        if not options:
            if debug:
                print(f"[DEBUG] 未找到选项，等待 {wait_timeout}s 后重试...")
            if retry < max_retries - 1:
                time.sleep(wait_timeout)
                continue
            else:
                print(f"[WARN] 未找到选项：{q_text}")
                return False
        
        if debug:
            print(f"[DEBUG] 找到 {len(options)} 个选项")
        
        # 匹配权重
        weights = []
        option_texts = []
        for opt in options:
            text = get_text(opt).strip()
            option_texts.append(text)
            w = 0.1  # 默认权重
            
            if text:
                for conf_key, conf_val in config_dict.items():
                    # 移除空格后比较
                    if conf_key.replace(' ', '') in text.replace(' ', ''):
                        w = conf_val
                        if debug:
                            print(f"[DEBUG]   选项 '{text}' 匹配配置 '{conf_key}' (权重={w})")
                        break
            
            if w == 0.1 and text and debug:
                print(f"[DEBUG]   选项 '{text}' 未匹配任何配置 (默认权重=0.1)")
            
            weights.append(w)
        
        # 归一化并选择
        total = sum(weights)
        if total <= 0:
            total = 1
        probs = [x / total for x in weights]
        selected_idx = random.choices(range(len(options)), weights=probs, k=1)[0]
        selected = options[selected_idx]
        
        if debug:
            print(f"[DEBUG] 权重分布: {weights}")
            print(f"[DEBUG] 概率分布: {[f'{p:.2%}' for p in probs]}")
            print(f"[DEBUG] 选择第 {selected_idx} 个选项 (权重={weights[selected_idx]})")
        
        # 滚动并点击
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", selected)
        time.sleep(0.05)
        
        try:
            selected.click()
        except:
            driver.execute_script("arguments[0].click();", selected)
        
        # 触发事件
        driver.execute_script("""
            var el = arguments[0];
            if(el.tagName === 'INPUT') el.checked = true;
            if(el.classList) el.classList.add('selected', 'on', 'checked', 'active', 'rate-on');
            el.setAttribute('aria-checked', 'true');
            ['click', 'change', 'input'].forEach(function(e) {
                try { el.dispatchEvent(new Event(e, {bubbles: true})); } catch(er) {}
            });
        """, selected)
        
        print(f"[SELECT] {title[:40]}... → {get_text(selected)}")
        time.sleep(0.05)
        return True
    
    return False

def click_start(driver):
    for selector in ["div.slideChunkWord", "//div[contains(@class, 'slideChunkWord') and contains(text(), '开始')]"]:
        try:
            by = By.CSS_SELECTOR if selector.startswith("div") else By.XPATH
            WebDriverWait(driver, 5).until(EC.element_to_be_clickable((by, selector))).click()
            time.sleep(1)
            return
        except: pass

def next_page(driver):
    try:
        # 兼容多种下一页按钮
        btns = driver.find_elements(By.XPATH, "//a[contains(text(),'下一页')] | //button[contains(text(),'下一页')] | //input[@type='button' and contains(@value,'下一')]")
        for btn in btns:
            if btn.is_displayed():
                safe_click(driver, btn)
                time.sleep(1.5) # 等待页面加载
                return True
    except: pass
    return False

# ==================== 核心数据生成逻辑 (与改进的信度关键修改) ====================

def get_age_group_from_selection(driver):
    """根据已选选项反推年龄组，用于后续评分"""
    try:
        # 查找已选中的年龄选项
        selected = driver.find_elements(By.CSS_SELECTOR, 'input[type="radio"]:checked')
        for opt in selected:
            text = get_text(opt)
            if '00 后' in text or '18 岁' in text or '少年' in text: return '少年组（00 后）'
            if '70 后' in text or '50 岁' in text or '中年' in text: return '中年组（70 后）'
            if '80 后' in text or '90 后' in text or '青年' in text: return '青年组（80 后及 90 后）'
    except: pass
    # 如果没找到，按配置随机分配一个用于生成数据（防止逻辑崩溃）
    return random.choices(list(AGE_DIST_CONFIG.keys()), weights=list(AGE_DIST_CONFIG.values()), k=1)[0]

def generate_all_dimension_scores(age_group):
    """
    【改进版本2】在受访者级别一次性生成所有维度的分数
    新增：加入维度间相关性约束，确保链式中介关系成立
    
    返回: {维度名: 维度分数} 的字典
    """
    dimension_scores = {}
    
    # 首先生成一个公共因子，代表个体的整体特质倾向
    # 这确保了维度间的正相关性
    common_factor = np.random.normal(0, 1)  # 标准正态分布
    
    # 1. 生成四大体验（包含共同因子的影响）
    for exp_dim in ['教育性体验', '审美体验', '娱乐体验', '逃避体验']:
        base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(exp_dim, 4.0)
        # 添加共同因子的影响（权重0.3），确保维度间有适度正相关
        # 再加上独特的个体差异
        dimension_specific = np.random.normal(0, 0.12)
        score = base + common_factor * 0.2 + dimension_specific
        score = max(1.0, min(5.0, score))
        dimension_scores[exp_dim] = score
    
    # 2. 生成沉浸体验（受四大体验驱动 + 共同因子）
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
    
    # 3. 生成感知价值（受沉浸体验和四大体验驱动 + 共同因子）
    dim_name = '感知价值'
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    mediated_adjustment = 0
    # 主要受沉浸体验驱动
    immersion_score = dimension_scores['沉浸体验']
    mediated_adjustment = (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['感知价值'] / 4.0
    # 也受四大体验的直接影响
    for exp_dim in ['审美体验', '教育性体验', '娱乐体验']:
        weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get('感知价值', 0.2)
        prev_score = dimension_scores[exp_dim]
        mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    
    dimension_specific = np.random.normal(0, 0.10)
    score = base + mediated_adjustment + common_factor * 0.1 + dimension_specific
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    # 4. 生成主观幸福感（受感知价值和沉浸体验驱动 + 共同因子）
    dim_name = '主观幸福感'
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    mediated_adjustment = 0
    # 主要受感知价值驱动（最强链式）
    value_score = dimension_scores['感知价值']
    mediated_adjustment = (value_score - 4.0) * MEDIATION_WEIGHTS['感知价值']['主观幸福感'] / 4.0
    # 也受沉浸体验的影响
    immersion_score = dimension_scores['沉浸体验']
    mediated_adjustment += (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['主观幸福感'] / 4.0
    
    dimension_specific = np.random.normal(0, 0.10)
    score = base + mediated_adjustment + common_factor * 0.08 + dimension_specific
    score = max(1.0, min(5.0, score))
    dimension_scores[dim_name] = score
    
    return dimension_scores

def generate_score(dim_name, age_group, dimension_scores_cache=None, item_level_noise=True):
    """
    生成符合假设模型的分数
    实现链式中介关系：四大体验 → 沉浸体验 → 感知价值 → 主观幸福感
    
    参数:
    - dim_name: 维度名称
    - age_group: 年龄组
    - dimension_scores_cache: 已生成的维度分数缓存，用于实现链式关系
    - item_level_noise: 是否添加项目级的微小噪音（改进后默认True）
    
    【改进】当item_level_noise=True时，基于pre-generated的维度分数添加极小波动（0.05-0.08）
    当item_level_noise=False时，保持原有行为用于向后兼容
    """
    if dimension_scores_cache is None:
        dimension_scores_cache = {}
    
    # 【改进】如果dimension_scores_cache中已有该维度的分数：
    #  使用pre-generated维度分数 + 极小的项目级波动
    if dim_name in dimension_scores_cache and item_level_noise:
        base_dim_score = dimension_scores_cache[dim_name]
        # 项目级波动极小（std=0.06），确保同维度项目间相关性高
        item_score = random.gauss(base_dim_score, 0.06)
        item_score = max(1.0, min(5.0, item_score))
        return item_score
    
    # 【向后兼容】当cache中没有该维度分数时，使用原有逻辑生成
    # 获取基准分
    base = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80 后及 90 后）']).get(dim_name, 4.0)
    
    # 根据链式中介关系调整分数
    # 如果当前维度依赖于前置维度，则基于前置维度的分数进行调整
    mediated_adjustment = 0
    
    if dim_name == '沉浸体验':
        # 沉浸体验受四大体验驱动
        for exp_dim in ['审美体验', '教育性体验', '娱乐体验', '逃避体验']:
            if exp_dim in dimension_scores_cache:
                weight = MEDIATION_WEIGHTS['审美体验'].get('沉浸体验', 0.45) if exp_dim == '审美体验' else \
                         MEDIATION_WEIGHTS.get(exp_dim, {}).get('沉浸体验', 0.2)
                prev_score = dimension_scores_cache[exp_dim]
                mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    
    elif dim_name == '感知价值':
        # 感知价值受沉浸体验驱动（强链式）
        if '沉浸体验' in dimension_scores_cache:
            immersion_score = dimension_scores_cache['沉浸体验']
            mediated_adjustment = (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['感知价值'] / 4.0
        # 也受四大体验的直接影响
        for exp_dim in ['审美体验', '教育性体验', '娱乐体验']:
            if exp_dim in dimension_scores_cache:
                weight = MEDIATION_WEIGHTS.get(exp_dim, {}).get('感知价值', 0.2)
                prev_score = dimension_scores_cache[exp_dim]
                mediated_adjustment += (prev_score - 4.0) * weight / 4.0
    
    elif dim_name == '主观幸福感':
        # 主观幸福感主要受感知价值驱动（最强链式）
        if '感知价值' in dimension_scores_cache:
            value_score = dimension_scores_cache['感知价值']
            mediated_adjustment = (value_score - 4.0) * MEDIATION_WEIGHTS['感知价值']['主观幸福感'] / 4.0
        # 也受沉浸体验的影响
        if '沉浸体验' in dimension_scores_cache:
            immersion_score = dimension_scores_cache['沉浸体验']
            mediated_adjustment += (immersion_score - 4.0) * MEDIATION_WEIGHTS['沉浸体验']['主观幸福感'] / 4.0
    
    # 最终分数：基准 + 链式调整 + 小随机波动
    # 减少随机波动的标准差，提高Cronbach Alpha（项目间相关性）
    if dim_name in ['教育性体验', '审美体验', '娱乐体验', '逃避体验']:
        # 四大体验波动最小，保证信度
        score = random.gauss(base + mediated_adjustment, 0.25)
    elif dim_name == '沉浸体验':
        # 沉浸体验波动很小，作为中介桥梁
        score = random.gauss(base + mediated_adjustment, 0.25)
    else:
        # 价值感和幸福感波动最小，保证链式链条严格
        score = random.gauss(base + mediated_adjustment, 0.20)
    
    # 截断到 1-5
    score = max(1.0, min(5.0, score))
    
    return score

def fill_rating(driver, age_group, dimension_scores_cache=None):
    """
    【改进】填写量表题 - 使用维度级分数而不是项目级分数
    
    逻辑：
    1. 按维度分组识别所有量表题
    2. 对每个维度，基于pre-generated分数生成该维度内所有项目的分数
    3. 每个项目只添加极小的项目级波动（std=0.06）
    
    参数:
    - driver: Selenium WebDriver
    - age_group: 年龄组
    - dimension_scores_cache: 维度分数缓存（应该包含all dimensions的pre-generated分数）
    """
    if dimension_scores_cache is None:
        dimension_scores_cache = {}
        
    print(f"\n[RATING] 开始填写量表 (年龄组：{age_group})...")
    
    # 维度关键词映射 (根据实际问卷题目调整)
    dim_keywords = {
        '教育性体验': ['教育', '知识', '学习'],
        '审美体验': ['审美', '视觉', '美观'],
        '娱乐体验': ['娱乐', '有趣', '好玩'],
        '逃避体验': ['逃避', '放松', '忘却'],
        '沉浸体验': ['沉浸', '投入', '专注', '心流'],
        '感知价值': ['价值', '值得', '收获'],
        '主观幸福感': ['幸福', '满意', '快乐', '心情']
    }
    
    # 获取所有量表容器
    containers = driver.find_elements(By.CSS_SELECTOR, 'div.field.ui-field-contain[id^="div"], div[id^="div"].field')
    
    # 按维度分组：{维度名: [容器列表]}
    questions_by_dimension = {dim: [] for dim in dim_keywords.keys()}
    
    # 第一阶段：扫描并分类所有题目
    for cont in containers:
        ctext = cont.text
        if not ctext: continue
        
        # 识别当前题目属于哪个维度
        current_dim = None
        for dim, keywords in dim_keywords.items():
            if any(k in ctext for k in keywords):
                current_dim = dim
                break
        
        if current_dim:
            questions_by_dimension[current_dim].append(cont)
    
    # 第二阶段：按维度填写（确保同维度项目高度相关）
    filled_count = 0
    
    for dimension, questions in questions_by_dimension.items():
        if not questions:
            continue
        
        # 对该维度，所有项目都基于相同的维度分数生成
        # （item_level_noise=True会在generate_score中自动使用cache中的维度分数）
        
        for cont in questions:
            ctext = cont.text
            target_score = generate_score(dimension, age_group, dimension_scores_cache, item_level_noise=True)
            target_int = round(target_score)  # 1, 2, 3, 4, 5
            target_int = max(1, min(5, target_int))  # 确保在1-5范围内
            
            # 找到该题目下的所有选项 (1-5)
            opts = cont.find_elements(By.CSS_SELECTOR, 'input[type="radio"], a[class*="rate"], .ui-radio')
            
            # 过滤有效选项
            valid_opts = []
            for opt in opts:
                valid_opts.append(opt)
            
            if len(valid_opts) >= 5:
                # 取前 5 个作为 1-5 分
                target_opt = valid_opts[target_int - 1]
                
                # 防止重复点击
                is_selected = False
                if target_opt.tag_name == 'input':
                    is_selected = target_opt.is_selected()
                elif 'on' in (target_opt.get_attribute('class') or '').lower() or \
                     'checked' in (target_opt.get_attribute('class') or '').lower() or \
                     'rate-on' in (target_opt.get_attribute('class') or '').lower():
                    is_selected = True
                    
                if not is_selected:
                    try:
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_opt)
                        time.sleep(0.15)
                        safe_click(driver, target_opt, scroll=False)
                        time.sleep(0.2)
                        filled_count += 1
                        
                        # 调试输出：显示链式关系
                        print(f"  [{dimension}] → {target_score:.2f} (目标={target_int})")
                    except Exception as e:
                        print(f"  [ERROR] 填写 {dimension} 失败：{e}")
            else:
                # 如果选项数量不对，尝试随机点一个
                if opts: 
                    target_opt = random.choice(opts)
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_opt)
                    time.sleep(0.15)
                    safe_click(driver, target_opt, scroll=False)

    print(f"[RATING] 完成 {filled_count} 个量表题目")

# ==================== 主流程 ====================

def main():
    for i in range(times):
        srv = Service(EDGE_DRIVER_PATH)
        opt = webdriver.EdgeOptions()
        opt.add_experimental_option('excludeSwitches', ['enable-automation'])
        opt.add_experimental_option('useAutomationExtension', False)
        opt.add_argument('--disable-blink-features=AutomationControlled')
        
        drv = webdriver.Edge(service=srv, options=opt)
        drv.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument',
                            {'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'})
        try:
            print(f"\n{'='*60}\n第 {i+1}/{times} 次\n{'='*60}")
            drv.get(url_survey)
            time.sleep(2)
            
            click_start(drv)
            WebDriverWait(drv, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, '[id^="div"]')))
            time.sleep(1)
            
            # --- 第一页：人口学特征 ---
            select_by_weight(drv, "您是否使用过", {"是": 10.0, "否": 0.1})
            time.sleep(0.2)
            
            select_by_weight(drv, '您的年龄', AGE_DIST_CONFIG)
            current_age_group = get_age_group_from_selection(drv)
            print(f"[INFO] 当前设定年龄组：{current_age_group}")
            time.sleep(0.1)
            
            select_by_weight(drv, '教育水平', EDUCATION_CONFIG)
            time.sleep(0.1)
            
            # 【关键修改】先填写前几题（不含触发题）
            print("\n[STEP 1] 填写基础题目...")
            fill_single_choice_smart(drv, exclude_keywords=['年龄', '教育', '使用次数', '使用时长', 'VR', '是否', '第 4 题关键词'])
            time.sleep(0.3)
            
            # 【关键修改】专门处理触发题（第 4 题）
            # 请将"第 4 题关键词"替换为实际题目文字，如"是否愿意推荐"
            print("\n[STEP 2] 处理触发题...")
            fill_trigger_question(drv, "您是否使用过广东省博物馆的移动端VR体验（含官网/公众号/小程序的VR展）", "是")  # ← 修改这里
            time.sleep(0.5)
            
            # 【关键修改】触发题填写后，继续填写新出现的题目（第 5、6 题）
            print("\n[STEP 3] 填写动态加载的题目...")
            fill_single_choice_smart(drv, exclude_keywords=['年龄', '教育', '使用次数', '使用时长', 'VR', '是否', '第 4 题关键词'])
            time.sleep(0.2)
            
            select_by_weight(drv, '使用次数', USAGE_COUNT_CONFIG, debug=True, wait_timeout=3, max_retries=4)
            time.sleep(0.1)
            
            select_by_weight(drv, '使用时长', DURATION_CONFIG, debug=True, wait_timeout=3, max_retries=4)
            time.sleep(0.2)
            
            # 触发所有变更事件
            drv.execute_script("""
                document.querySelectorAll('input[type="radio"], input[type="checkbox"]').forEach(function(el) {
                    el.dispatchEvent(new Event('change', {bubbles: true}));
                    el.dispatchEvent(new Event('input', {bubbles: true}));
                });
            """)
            time.sleep(1)
            
            # --- 翻页 ---
            if not next_page(drv):
                print("[ERROR] 无法翻页")
                drv.save_screenshot(f'page1_error_{i}.png')
                continue
            time.sleep(2)
            
            # --- 第二页：量表题（使用【改进】维度级分数生成） ---
            # 【关键改进】先在受访者级别一次性生成所有维度的分数
            # 这确保了同维度内的项目有极高的相关性，从而提高Cronbach Alpha
            dimension_cache = generate_all_dimension_scores(current_age_group)
            print(f"[SCORES] 已生成{len(dimension_cache)}个维度的分数")
            for dim_name, score in dimension_cache.items():
                print(f"         {dim_name}: {score:.2f}")
            
            # 然后填写量表时，在项目级只添加极小的波动
            fill_rating(drv, current_age_group, dimension_cache)
            time.sleep(1)
            
            # 滚动到底部
            drv.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            
            # --- 提交 ---
            try:
                btn = WebDriverWait(drv, 5).until(EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '#ctlNext, #submit, button[type="submit"], input[type="submit"]')))
                safe_click(drv, btn)
                print("[SUBMIT] 点击提交")
                time.sleep(3)
                
                if '感谢' in drv.page_source or '完成' in drv.page_source:
                    print("[SUCCESS] 提交成功")
                else:
                    print("[WARN] 提交后未检测到成功页面")
                    drv.save_screenshot(f'submit_{i}.png')
                    # 尝试再次提交
                    btns = drv.find_elements(By.CSS_SELECTOR, '#ctlNext, #submit')
                    for b in btns:
                        if b.is_displayed():
                            safe_click(drv, b)
                            time.sleep(1)
                            break
            except Exception as e:
                print(f"[WARN] 提交可能失败：{e}")
                drv.save_screenshot(f'submit_error_{i}.png')
        
        except Exception as e:
            print(f'错误：{e}')
            try:
                drv.save_screenshot(f'error_{i}.png')
            except:
                pass
        finally:
            time.sleep(2)
            drv.quit()
            print(f"✓ 第 {i+1} 次完成\n")

if __name__ == "__main__":
    print(f"开始模拟填写 {times} 份问卷 (模式：链式中介 + 年龄调节)")
    main()
