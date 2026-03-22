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
times = 30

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

# ========== 维度基准分配置 (1-5分) ==========
# 重要：所有维度平均分不低于4.0分，在此基础上体现年龄差异
# 链式逻辑：四大体验 (4.5-5.0) > 沉浸体验 (4.3-4.8) > 感知价值 (4.1-4.6) > 主观幸福感 (4.0-4.5)
DIMENSION_BASE_SCORES = {
    '少年组（00后）': {
        # 少年：娱乐体验最高，其他体验也保持高分
        '教育性体验': 4.1,        # 相对较低但不低于4.0
        '审美体验': 4.5,           # 中等偏高
        '娱乐体验': 4.7,           # 最高！
        '逃避体验': 4.5,           # 中等偏高
        '沉浸体验': 4.6,           # 较高
        '感知价值': 4.3,           # 中等偏高
        '主观幸福感': 4.5           # 中等
    },
    '青年组（80后及90后）': {
        # 青年：各维度均衡且都较高
        '教育性体验': 4.3,        # 较高
        '审美体验': 4.5,           # 较高
        '娱乐体验': 4.4,           # 较高
        '逃避体验': 4.5,           # 较高
        '沉浸体验': 4.2,           # 较高
        '感知价值': 4.5,           # 较高
        '主观幸福感': 4.4           # 较高
    },
    '中年组（70后）': {
        # 中年：教育体验最高，其他体验保持在4.0以上但相对较低
        '教育性体验': 4.6,        # 最高！
        '审美体验': 4.3,           # 中等
        '娱乐体验': 4.0,           # 下限（娱乐体验权重最低）
        '逃避体验': 4.0,           # 下限
        '沉浸体验': 4.1,           # 略高于下限
        '感知价值': 4.2,           # 中等
        '主观幸福感': 4.3           # 中等
    }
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
    # 新增：尝试通过类名 slideChunkWord 定位（用户提供）
    try:
        # 使用正确的类名大小写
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

    # 尝试通过 XPath 结合文本和类名定位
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

    # 如果以上都失败，打印提示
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
        # 获取题目标题
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        # 检查是否需要排除
        should_skip = False
        for exclude_text in exclude_questions:
            if exclude_text in title:
                should_skip = True
                break
        
        if should_skip:
            continue
        
        # 跳过评分题（有rate-off链接的题目）
        if q.find_elements(By.CSS_SELECTOR, 'a.rate-off, a[class*="rate"]'):
            continue
        
        # 找单选选项
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        if not options:
            continue
        
        # 找未选中的选项
        unselected = [opt for opt in options 
                     if not (opt.is_selected() or 'checked' in (opt.get_attribute('class') or ''))]
        
        if unselected:
            selected = random.choice(unselected)
            safe_click(driver, selected)
            filled_count += 1
            
            # 设置checked属性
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
    # 触发事件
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
    为每个虚拟受访者生成一致的人格特征（提高克隆巴赫α值）
    
    核心思想：为该受访者分配一个"潜在倾向分"（1-5），
    然后根据年龄组的维度权重（AGE_DIMENSION_WEIGHTS）来调整各维度的倾向，
    这样可以保证项目间有高度相关性，同时体现年龄组差异
    
    返回: {
        'overall_tendency': 整体倾向分(1-5),
        '教育性体验': 该维度倾向分,
        '审美体验': 该维度倾向分,
        ...
    }
    """
    # 第一步：为该受访者分配整体倾向分（考虑年龄）
    # 修改：大幅提高正面评价比例，倾向选择4-5分（满意、很满意）
    if age_group == '少年组（00后）':
        overall_tendency = random.choices(
            [1, 2, 3, 4, 5],
            weights=[0.02, 0.05, 0.13, 0.40, 0.40],
            k=1
        )[0]
        description = "少年组(高分倾向)"
    elif age_group == '中年组（70后）':
        # 中年组：倾向于中等偏高，现在更倾向高分
        overall_tendency = random.choices(
            [1, 2, 3, 4, 5],
            weights=[0.03, 0.08, 0.15, 0.37, 0.37],
            k=1
        )[0]
        description = "中年组(高分倾向)"
    else:  # 青年组或未知
        # 青年组：倾向于高分，不再均匀分布
        overall_tendency = random.choices(
            [1, 2, 3, 4, 5],
            weights=[0.03, 0.07, 0.17, 0.38, 0.35],
            k=1
        )[0]
        description = "青年组(高分倾向)"
    
    print(f"\n[PROFILE] 生成受访者特征: {description}")
    print(f"  [倾向] 整体倾向分: {overall_tendency}")
    
    # 第二步：根据年龄组权重为每个维度分配倾向
    # 关键改进：使用AGE_DIMENSION_WEIGHTS来调整各维度
    # 权重>1.2的维度应该倾向更高分；权重<0.9的维度倾向更低分
    age_weights = AGE_DIMENSION_WEIGHTS.get(age_group, AGE_DIMENSION_WEIGHTS['青年组（80后及90后）'])
    
    profile = {
        'overall_tendency': overall_tendency,
    }
    
    for dimension in ['教育性体验', '审美体验', '娱乐体验', '逃避体验', '沉浸体验', '感知价值', '主观幸福感']:
        weight = age_weights.get(dimension, 1.0)
        
        # ===== 重要改进：维度倾向分基于该维度的基准分 =====
        # 从DIMENSION_BASE_SCORES中获取基准分作为起点
        base_tendency = DIMENSION_BASE_SCORES.get(age_group, DIMENSION_BASE_SCORES['青年组（80后及90后）']).get(dimension, 4.0)
        
        # 根据权重调整倾向分：
        # 高权重(>1.2) → 基准分 + 0.2~0.8 的提升（更倾向高分）
        # 正常权重(0.9-1.2) → 基准分 + 0~0.4 的微调
        # 低权重(<0.9) → 基准分 维持不变或略微波动
        if weight >= 1.2:
            # 高权重维度：在基准分基础上进一步拉高
            adjustment = random.uniform(0.2, 0.8)
        elif weight >= 0.9:
            # 正常权重维度：基准分 + 小波动
            adjustment = random.uniform(-0.2, 0.4)
        else:
            # 低权重维度：基准分保持稳定
            adjustment = random.uniform(-0.15, 0.15)
        
        dimension_tendency = max(4.0, min(5.0, base_tendency + adjustment))  # 确保在4.0-5.0之间
        profile[dimension] = round(dimension_tendency, 1)
    
    print(f"  [维度倾向]")
    for dim, score in profile.items():
        if dim != 'overall_tendency':
            weight = age_weights.get(dim, 1.0)
            print(f"    - {dim}: {score:.1f} (权重: {weight})")
    
    return profile

def fill_all_rating_questions_robust(driver, respondent_profile, age_group=None):
    """
    填写所有量表题（基于受访者人格特征，提高克隆巴赫α值）
    
    参数:
    - respondent_profile: 由generate_respondent_profile()生成的字典
    - age_group: 年龄组（可选，用于额外的权重调整）
    
    核心机制：
    1. 识别每个量表题的维度
    2. 从respondent_profile中获取该维度的倾向分
    3. 选择接近该倾向分的选项（通常是4-5分或1-2分）
    4. 这样保证了高倾向的受访者整体倾向高分，低倾向的倾向低分
    5. 结果：项目间高度相关，克隆巴赫α值高
    """
    print("\n[RATING] 开始填写量表题（使用受访者特征）...")
    
    # 获取该受访者的整体倾向
    overall_tendency = respondent_profile.get('overall_tendency', 3)
    
    rating_containers = driver.find_elements(By.CSS_SELECTOR, 'div.field.ui-field-contain[id^="div"]')
    total_filled = 0
    
    print(f"  [DEBUG] 找到 {len(rating_containers)} 个量表题容器")
    
    for container in rating_containers:
        rows = container.find_elements(By.CSS_SELECTOR, 'tr[tp="d"], tr')
        if not rows:
            continue
        
        container_id = container.get_attribute('id')
        container_text = container.text
        
        # ========== 识别量表题的维度 ==========
        current_dimension = '娱乐体验'  # 默认
        container_text_lower = container_text.lower()
        
        # 精确匹配维度关键词
        if '教育' in container_text_lower:
            current_dimension = '教育性体验'
        elif '审美' in container_text_lower:
            current_dimension = '审美体验'
        elif '娱乐' in container_text_lower:
            current_dimension = '娱乐体验'
        elif '逃避' in container_text_lower:
            current_dimension = '逃避体验'
        elif '沉浸' in container_text_lower:
            current_dimension = '沉浸体验'
        elif '价值' in container_text_lower:
            current_dimension = '感知价值'
        elif '幸福感' in container_text_lower:
            current_dimension = '主观幸福感'
        
        # ========== 获取该维度的目标倾向分 ==========
        target_tendency = respondent_profile.get(current_dimension, overall_tendency)
        
        print(f"  处理: {container_id}")
        print(f"    维度: {current_dimension}")
        print(f"    目标倾向分: {target_tendency}")
        print(f"    项目数: {len(rows)}")
        
        for row_idx, row in enumerate(rows):
            options = row.find_elements(By.CSS_SELECTOR, 'a[class*="rate"]')
            if not options:
                continue
            
            # 找未选中的选项
            unselected = [opt for opt in options if 'rate-on' not in (opt.get_attribute('class') or '')]
            
            if unselected:
                # ========== 核心改进：根据维度权重和倾向分选择选项 ==========
                # 权重体现研究结论：
                # - 高权重维度(>1.2) → 倾向高分(4-5)
                # - 中等权重维度(0.9-1.2) → 倾向3-5分
                # - 低权重维度(<0.9) → 倾向1-3分
                
                total_options = len(unselected)
                
                # 根据当前维度的权重调整分数倾向
                # 获取该维度在当前年龄组的权重
                age_weights = AGE_DIMENSION_WEIGHTS.get(age_group, AGE_DIMENSION_WEIGHTS['青年组（80后及90后）'])
                dimension_weight = age_weights.get(current_dimension, 1.0)
                
                print(f"    [权重] 维度 '{current_dimension}' 的权重: {dimension_weight}")
                
                weights = []
                for opt_idx in range(total_options):
                    # opt_idx为0表示1分，1表示2分，...4表示5分
                    score_value = opt_idx + 1  # 转换为实际分数
                    
                    # ===== 重要：确保所有维度平均分不低于4.0 =====
                    # 新逻辑：所有维度都涵盖4分以上的高分范围，只是倾向不同
                    if dimension_weight >= 1.2:
                        # 高权重维度（中年的教育体验、少年的娱乐体验）：强烈倾向4.5-5分
                        if score_value <= 3:
                            weight = 0.02  # 极低概率
                        elif score_value == 4:
                            weight = 1.0
                        elif score_value == 5:
                            weight = 2.5  # 5分概率最高
                    elif dimension_weight >= 0.9:
                        # 中等权重维度（大多数情况）：倾向4.2-4.8分
                        if score_value <= 3:
                            weight = 0.05  # 很低概率
                        elif score_value == 4:
                            weight = 1.2
                        elif score_value == 5:
                            weight = 1.3
                    else:
                        # 低权重维度（中年的娱乐/逃避体验）：倾向4.0-4.3分
                        # 关键：依然保持在4分以上！只是更多选择4而非更高的5
                        if score_value <= 3:
                            weight = 0.01  # 极低概率
                        elif score_value == 4:
                            weight = 2.0  # 4分权重最高
                        elif score_value == 5:
                            weight = 0.3  # 5分较低概率
                    
                    weights.append(weight)
                
                # 归一化权重
                total_weight = sum(weights)
                if total_weight > 0:
                    probs = [w / total_weight for w in weights]
                else:
                    probs = [1.0 / len(weights)] * len(weights)
                
                # 按概率选择
                selected_idx = random.choices(range(len(unselected)), weights=probs, k=1)[0]
                selected = unselected[selected_idx]
                selected_score = selected_idx + 1  # 选中的分数
                
                # 点击选项
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", selected)
                time.sleep(0.05)
                
                try:
                    selected.click()
                except:
                    driver.execute_script("arguments[0].click();", selected)
                
                # 确保rate-on类被添加
                driver.execute_script("""
                    arguments[0].classList.add('rate-on');
                    arguments[0].classList.remove('rate-off', 'rate-offlarge');
                """, selected)
                
                print(f"    项目{row_idx+1}: 目标倾向{target_tendency}分 → 选择{selected_score}分")
                
                total_filled += 1
                time.sleep(0.05)
    
    print(f"  ✓ 完成: 填写了 {total_filled} 行，所有项目围绕受访者特征保持一致性\n")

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

    # 等待当前页特征消失
    if current_page_text:
        try:
            WebDriverWait(driver, timeout).until(
                EC.invisibility_of_element_located((By.XPATH, f"//*[contains(text(), '{current_page_text}')]"))
            )
        except TimeoutException:
            print(f"警告：当前页文本「{current_page_text}」未消失")

    # 等待下一页特征出现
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
    """
    根据题目文本和选项文本选择单选题答案
    
    参数:
    - question_text: 题目标题中的关键词
    - target_text: 要选择的选项中的关键词
    
    返回: True 如果选择成功，False 否则
    """
    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    
    for q in questions:
        # 获取题目标题
        try:
            title_elem = q.find_element(By.CSS_SELECTOR, '.div_title, .field-label, .title_name, .itemtitlespan')
            title = title_elem.text.strip()
        except:
            title = q.text.strip().split('\n')[0] if q.text else ''
        
        # 检查是否是目标题目
        if question_text not in title:
            continue
        
        print(f"[SINGLE] 处理题目: {title[:40]}... -> 选择: {target_text}")
        
        # 查找所有单选选项（包括原生radio和模拟元素）
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio')
        
        if not options:
            print(f"  警告: 未找到单选选项")
            return False
        
        # 遍历选项，找到目标选项
        for opt in options:
            # 获取选项文本
            opt_text = opt.text.strip()
            
            if not opt_text:
                # 尝试从关联label获取文本
                try:
                    if opt.tag_name == 'input':
                        label = opt.find_element(By.XPATH, 'following-sibling::label')
                        opt_text = label.text.strip()
                except:
                    opt_text = opt.get_attribute('title') or ''
            
            # 检查是否匹配目标文本
            if target_text not in opt_text:
                continue
            
            # 检查是否已选中
            is_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            
            if is_checked:
                print(f"  已选中: {opt_text}")
                return True
            
            # 点击选项
            print(f"  点击选项: {opt_text}")
            safe_click(driver, opt, scroll=True)
            time.sleep(0.05)
            
            # 确保checked属性被设置
            if opt.tag_name == 'input':
                driver.execute_script("arguments[0].checked = true;", opt)
            else:
                driver.execute_script("arguments[0].classList.add('checked');", opt)
            
            # 触发事件通知后端
            driver.execute_script("""
                arguments[0].dispatchEvent(new Event('click', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            """, opt)
            
            time.sleep(0.05)
            
            # 验证选中状态
            is_now_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            print(f"  选择完成 (checked={is_now_checked})")
            
            return True
        
        # 没有找到匹配的选项
        print(f"  错误: 未找到包含'{target_text}'的选项")
        return False
    
    # 没有找到题目
    print(f"  错误: 未找到包含'{question_text}'的题目")
    return False


def select_multi_by_text(driver, question_text, target_texts):
    """
    根据题目文本和选项文本选择多选题
    """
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
        
        # 查找多选选项
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="checkbox"], .ui-checkbox')
        
        if not options:
            print(f"  警告: 未找到多选选项")
            return False
        
        # 遍历选项，找到匹配的
        for opt in options:
            opt_text = opt.text.strip() if opt.text else ''
            
            if not opt_text:
                try:
                    if opt.tag_name == 'input':
                        label = opt.find_element(By.XPATH, 'following-sibling::label')
                        opt_text = label.text.strip()
                except:
                    pass
            
            # 检查是否匹配
            matched = any(target in opt_text for target in target_texts)
            if not matched:
                continue
            
            # 检查是否已选中
            is_checked = opt.is_selected() if opt.tag_name == 'input' else 'checked' in (opt.get_attribute('class') or '')
            if is_checked:
                continue
            
            # 点击选项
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
    """
    根据指定的概率分布，为匹配题目文本的单选题（含量表题）选择对应选项。
    支持原生radio、模拟单选按钮(.ui-radio)以及评分链接(a.rate-off等)。
    """
    # 尝试多种标题元素定位（覆盖常见类名和纯文本）
    title_xpath = f"//span[contains(text(), '{question_text}')] | " \
                  f"//div[contains(text(), '{question_text}')] | " \
                  f"//*[@class='div_title' and contains(., '{question_text}')] | " \
                  f"//*[@class='itemtitlespan' and contains(., '{question_text}')]"
    try:
        title_elem = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, title_xpath))
        )
        # 向上找到 id 以 div 开头的父级（题目容器）
        question_div = title_elem.find_element(By.XPATH, "./ancestor::div[starts-with(@id, 'div')]")
    except TimeoutException:
        print(f"未找到包含题目文本「{question_text}」的题目")
        return False

    # 获取该题目下的所有可点击选项（兼容各种题型）
    options = question_div.find_elements(By.CSS_SELECTOR,
        'input[type="radio"], .ui-radio, a.rate-off, a[class*="rate"], .rate-off')
    if len(options) == 0:
        print(f"题目「{question_text}」下未找到任何选项")
        return False

    n_options = len(options)
    # 构建与选项数等长的概率列表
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
    """
    处理提交后的验证页面。可能会出现：
    1. 安全验证页面（可能有新的提交按钮）
    2. 成功提交页面
    3. 其他验证流程
    
    流程：
    - 等待页面稳定
    - 检查是否有提交按钮
    - 如果有，点击并再次等待
    - 如果没有，等待一会儿后返回
    """
    print("\n=== 处理提交后的验证流程 ===")
    
    # 第一步：等待页面加载稳定（最多15秒）
    print("等待页面加载稳定...")
    time.sleep(2)
    
    # 第二步：检查是否出现了验证页面或新的提交按钮
    start_time = time.time()
    found_submit_button = False
    
    while time.time() - start_time < timeout:
        try:
            # 尝试找到提交按钮（可能的多种选择器）
            submit_buttons = driver.find_elements(By.CSS_SELECTOR, 
                '#ctlNext, #submit, button[type="submit"], input[type="submit"], '
                '.submit-btn, .btn-submit, [class*="submit"], a[onclick*="next"]')
            
            for btn in submit_buttons:
                # 检查按钮是否可见和可交互
                try:
                    if btn.is_displayed():
                        btn_text = btn.text or btn.get_attribute('value') or ''
                        print(f"  找到提交/下一步按钮: {btn_text[:30]}")
                        
                        # 检查按钮是否真的是新的提交按钮（而不是页面加载中的隐藏按钮）
                        btn_class = btn.get_attribute('class') or ''
                        btn_id = btn.get_attribute('id') or ''
                        
                        # 尝试点击
                        try:
                            safe_click(driver, btn, scroll=True)
                            print(f"  ✓ 已点击提交按钮")
                            found_submit_button = True
                            time.sleep(2)
                            
                            # 再等待一次页面加载
                            print("  等待页面响应...")
                            time.sleep(3)
                            
                            # 检查是否继续有提交按钮（可能是多层验证）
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
                            
                            # 只点击一个按钮后返回
                            return True
                        except Exception as e:
                            print(f"  ✗ 点击提交按钮失败: {e}")
                except:
                    pass
            
            # 如果没有找到可交互的提交按钮，检查当前页面状态
            current_url = driver.current_url
            page_source = driver.page_source
            
            # 检查是否有成功提示信息
            if '提交成功' in page_source or '感谢您' in page_source or 'success' in page_source.lower():
                print("  ✓ 检测到成功提示信息，问卷可能已成功提交")
                return True
            
            # 检查是否页面已经改变（从原来的问卷页面跳转到其他页面）
            if 'next' not in current_url.lower() and current_url != driver.current_url:
                print("  ✓ 页面已跳转，提交可能已完成")
                return True
            
            # 等待后重新检查
            time.sleep(1)
        
        except Exception as e:
            print(f"  检查过程出错: {e}")
            time.sleep(1)
    
    # 超时处理：如果15秒后没有找到提交按钮
    if not found_submit_button:
        print(f"  [WARN] 在{timeout}秒内未找到新的提交按钮")
        print("  等待3秒后检查最终状态...")
        time.sleep(3)
        
        # 最后检查一次是否有隐藏的提交按钮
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
    """
    捕获第一页中选中的年龄选项
    返回: "少年组（00后）" / "青年组（80后及90后）" / "中年组（70后）" / None
    """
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
    """
    根据概率权重选择单选题
    options_weights: {"选项1": 权重, "选项2": 权重, ...}
    manual_index: 如果指定，直接选择该索引的选项（用于手动设置）
    返回: True/False
    """
    def get_option_text(opt):
        """
        从选项元素中提取文本，使用多种备选方法确保能获取到文本
        """
        # 方法1: 直接从元素的 text 属性获取
        text = opt.text.strip() if opt.text else ''
        if text:
            return text

        # 方法2: 尝试从关联的label标签获取（input后面是label）
        if not text:
            try:
                label = opt.find_element(By.XPATH, 'following-sibling::label')
                text = label.text.strip()
                if text:
                    return text
            except:
                pass

        # 方法3: 尝试从上级label获取（input在label内）
        if not text:
            try:
                parent_label = opt.find_element(By.XPATH, 'ancestor::label')
                text = parent_label.text.strip()
                if text:
                    return text
            except:
                pass

        # 方法4: 尝试从前面的label获取
        if not text:
            try:
                label = opt.find_element(By.XPATH, 'preceding-sibling::label')
                text = label.text.strip()
                if text:
                    return text
            except:
                pass

        # 方法5: 尝试从同级div获取（可能包含文本的容器）
        if not text:
            try:
                parent_div = opt.find_element(By.XPATH, 'parent::div')
                text = parent_div.text.strip()
                if text:
                    # 只取第一行（可能有多行，我们只要标签行）
                    text = text.split('\n')[0].strip()
                    if text:
                        return text
            except:
                pass

        # 方法6: 从元素属性获取
        if not text:
            maybe_text = opt.get_attribute('value') or opt.get_attribute('title') or ''
            text = maybe_text.strip()
            if text:
                return text

        # 方法7: 尝试从整个容器的text content获取相邻的文本
        if not text:
            try:
                container = opt.find_element(By.XPATH, 'ancestor::div[contains(@id, "div")]')
                all_text = container.text
                # 这是最后的手段，可能会得到太多文本
                if all_text:
                    # 尝试找到与这个option相关的行
                    lines = all_text.split('\n')
                    if len(lines) > 1:
                        # 假设选项在单独的行,找最短的非空行作为候选
                        short_lines = [l.strip() for l in lines if l.strip() and len(l.strip()) < 20]
                        if short_lines:
                            text = short_lines[0]
            except:
                pass

        return text

    questions = driver.find_elements(By.CSS_SELECTOR, '[id^="div"]')
    
    # 调试：收集所有问题信息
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

        # 尝试多种选择器来获取选项
        options = q.find_elements(By.CSS_SELECTOR, 'input[type="radio"], .ui-radio, a.rate-off, a[class*="rate"]')
        
        # 如果用上面的选择器找不到，尝试更宽泛的选择器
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

                # 优先使用精确匹配
                weight = options_weights.get(opt_text)
                
                if weight is None:
                    # 尝试模糊匹配（部分文本）
                    for key, w in options_weights.items():
                        if key and key in opt_text:
                            weight = w
                            print(f"    [选项{opt_idx+1}] ✓ 模糊匹配: '{opt_text}' 包含 '{key}' -> 权重={w}")
                            break

                if weight is None:
                    # 如果还是未找到，尝试反向匹配
                    for key, w in options_weights.items():
                        if key and opt_text and opt_text in key:
                            weight = w
                            print(f"    [选项{opt_idx+1}] ✓ 反向匹配: '{key}' 包含 '{opt_text}' -> 权重={w}")
                            break
                
                if weight is None:
                    weight = 1.0
                    print(f"    [选项{opt_idx+1}] ⚠ 未匹配，使用默认权重=1.0")

                weights.append(max(weight, 0.0))

            print(f"\n  [DEBUG] ===== 权重匹配结果 =====")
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
        # ==================== 进度条显示 ====================
        progress_percent = int((i / times) * 100)
        progress_bar = '█' * (progress_percent // 5) + '░' * (20 - progress_percent // 5)
        print(f"\n{'='*70}")
        print(f"【进度】 [{progress_bar}] {progress_percent}% ({i+1}/{times})")
        print(f"{'='*70}")
        
        service = Service(EDGE_DRIVER_PATH)
        option = webdriver.EdgeOptions()
        option.add_experimental_option('excludeSwitches', ['enable-automation'])
        option.add_experimental_option('useAutomationExtension', False)
        # 抑制浏览器日志输出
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

            # ---------- 第一页（只有单选题） ----------
            # 如有特定题目（如“是否使用过”），保留
            # 其他所有单选题（不包含评分题）由 danxuan 处理
            vr_question = "您是否使用过广东省博物馆的移动端VR体验（含官网/公众号/小程序的VR展）"
            select_single_by_text(driver, vr_question, "是")
            
            # VR问题已在select_single_by_text中处理（设置checked和触发事件）
            time.sleep(0.05)
            
            # 年龄选项 - 使用权重选择
            print("\n[PAGE1] 填写年龄...")
            select_with_probability(driver, '您的年龄', AGE_GROUP_CONFIG)
            time.sleep(0.05)
            
            # 教育水平选项 - 使用权重选择
            print("[PAGE1] 填写教育水平...")
            select_with_probability(driver, '您的教育水平', EDUCATION_CONFIG)
            time.sleep(0.05)
            
            # 继续填写其他题目
            danxuan(driver, exclude_questions=[
                "您的年龄",
                "您的教育水平",
                vr_question,
                "您使用广东省博物馆移动端VR体验的次数",  # 第5题 - 用概率填写
                "您使用该移动端VR体验的时长"              # 第6题 - 用概率填写
            ])
            time.sleep(0.05)
            
            # 在第一页直接填写第5题和第6题（这两题在选择"是"后会显示）
            print("[PAGE1] 填写使用次数...")
            select_with_probability(driver, '您使用广东省博物馆移动端VR体验的次数', USAGE_COUNT_CONFIG)
            time.sleep(0.05)
            print("[PAGE1] 填写使用时长...")
            select_with_probability(driver, '您使用该移动端VR体验的时长', DURATION_CONFIG)
            time.sleep(0.05)
            
            # 翻页前最后等待表单稳定
            time.sleep(0.1)
            # 强制触发所有表单元素的验证事件
            driver.execute_script("""
                var inputs = document.querySelectorAll('input[type="hidden"], input[type="radio"], input[type="checkbox"]');
                inputs.forEach(function(input) {
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                });
            """)
            time.sleep(0.5)

            # 翻页到第二页
            if not click_next_page(driver, "您是否使用过", "义务教育是几年"):
                print("翻页失败，退出")
                break
            
            # ========== 诊断第二页 ==========
            # diagnose_page(driver)  # 已注释，不输出诊断信息
            
            # ========== 捕获年龄（用于后续特征调整） ==========
            age_group = get_selected_age(driver)
            print(f"\n[INFO] 本次年龄组: {age_group}")

            # ========== 生成受访者人格特征（提高克隆巴赫α值） ==========
            respondent_profile = generate_respondent_profile(age_group)

            # ---------- 第二页（含评分题） ----------
            # 注意：第5、6题已在第一页填写过了，这里不需要再填
            
            # 第1步：填写量表题（根据受访者特征）
            fill_all_rating_questions_robust(driver, respondent_profile, age_group)
            time.sleep(0.1)
            
            # 第2步：填特定题目（确保答案是对的）
            select_single_by_text(driver, '义务教育是几年？', "9")
            time.sleep(0.1)
            
            # 滚动到底部
            gundong(driver, 600)
            time.sleep(0.1)

            # 提交
            print("\n[SUBMIT] 提交问卷...")
            submit_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '#ctlNext'))
            )
            safe_click(driver, submit_btn)
            print(f'第{i+1}次问卷已提交')
            time.sleep(0.5)
            
            # 提交后验证处理（3次重试）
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