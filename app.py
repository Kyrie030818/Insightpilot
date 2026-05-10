import streamlit as st
import hashlib
from llm_client import LLMClient
from prompts import build_feedback_analysis_prompt

# 页面基本配置
st.set_page_config(
    page_title="InsightPilot | AI 用户反馈分析",
    page_icon="✨",
    layout="wide" # 为了能放下左右结构的 Hero，改回 wide，但主工作区我们会控制最大宽度
)

# ================= 全局高级 CSS 注入 (浅色 SaaS 风格) =================
st.markdown("""
<style>
    /* 全局浅色背景与排版重置 */
    .stApp {
        background-color: #F7F8FA; /* 干净的浅灰白底色 */
        background-image: radial-gradient(#D1D5DB 1px, transparent 1px);
        background-size: 24px 24px;
        color: #111827; /* 深灰近黑 */
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* 隐藏默认元素 */
    [data-testid="collapsedControl"] { display: none; }
    header { background-color: transparent !important; }
    
    /* Streamlit 原生文本颜色覆盖 (浅色适配) */
    .stMarkdown, .stText, p, h1, h2, h3, h4, h5, h6, label {
        color: #111827 !important;
    }
    .stCaption, .stCaption p {
        color: #6B7280 !important; /* 中灰辅助色 */
    }
    
    /* 渐变文本 (针对浅色底) */
    .linear-gradient-text {
        background: linear-gradient(to right, #2563EB 0%, #7C3AED 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.02em;
    }
    
    /* 高级工作流纯白卡片 */
    .linear-card {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 24px;
        border: 1px solid #E5E7EB; /* 浅灰细腻边框 */
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.03); /* 轻阴影 */
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .linear-card:hover {
        border-color: #D1D5DB;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
    }
    
    /* ================= 右侧深色预览面板 (视觉锚点) ================= */
    .dark-preview-card {
        background: #121214;
        border-radius: 12px;
        padding: 24px;
        border: 1px solid #27272A;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.2), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
        color: #EDEDEF;
    }
    .dark-preview-card .mock-header {
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #71717A;
        font-weight: 600;
        margin-bottom: 12px;
        border-bottom: 1px solid #27272A;
        padding-bottom: 8px;
    }
    .dark-preview-card .mock-tag {
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 500;
        margin-right: 6px;
        margin-bottom: 6px;
        border: 1px solid rgba(255,255,255,0.1);
    }
    .dark-preview-card .tag-p0 { background: #451A1E; color: #FCA5A5; border-color: #7F1D1D; } 
    .dark-preview-card .tag-p1 { background: #422006; color: #FDBA74; border-color: #7C2D12; } 
    .dark-preview-card .tag-theme { background: #18181B; color: #D4D4D8; border-color: #3F3F46; } 
    
    .dark-preview-card .mock-list-item {
        display: flex;
        flex-direction: column;
        margin-bottom: 16px;
        background: #18181B;
        border: 1px solid #27272A;
        border-radius: 8px;
        padding: 12px;
    }
    .dark-preview-card .mock-list-item:last-child { margin-bottom: 0; }
    /* ============================================================== */

    /* 主干步骤数字徽标 (浅色现代风格) */
    .step-header-container {
        display: flex;
        align-items: center;
        margin-bottom: 16px;
        padding-bottom: 12px;
        border-bottom: 1px solid #F3F4F6;
    }
    .step-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        background: #EFF6FF; /* 极浅蓝底 */
        color: #2563EB; /* 品牌蓝字 */
        border-radius: 6px; /* 方形微圆角替代纯圆 */
        font-weight: 700;
        font-size: 13px;
        margin-right: 12px;
    }
    
    /* 原生组件深度定制：输入框和 Select (浅色质感) 
       移除所有覆盖以解决选中值不可见问题，恢复 Streamlit 默认浅色主题样式 
    */
    
    /* 原生组件深度定制：Tabs (Segmented Control 浅色风格) */
    [data-baseweb="tab-list"] {
        background-color: #F3F4F6;
        border-radius: 8px;
        padding: 4px;
        border: 1px solid #E5E7EB !important;
        gap: 4px;
        margin-bottom: 16px;
    }
    [data-baseweb="tab"] {
        background-color: transparent !important;
        color: #6B7280 !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 6px 16px !important;
        font-weight: 500 !important;
        font-size: 13px !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #111827 !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    /* CTA 按钮区块美化 (浅色实心主按钮) */
    .cta-container {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 32px;
        text-align: center;
        margin-top: 32px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
    .stButton>button[kind="primary"] {
        background: #2563EB; /* 品牌主色蓝 */
        color: #FFFFFF !important;
        border: none;
        border-radius: 8px;
        padding: 12px 32px;
        font-weight: 600;
        font-size: 15px;
        transition: all 0.2s ease;
        margin-top: 16px;
        box-shadow: 0 4px 6px -1px rgba(37, 99, 235, 0.3);
    }
    .stButton>button[kind="primary"]:hover:not(:disabled) {
        background: #1D4ED8;
        transform: translateY(-1px);
        box-shadow: 0 6px 12px -2px rgba(37, 99, 235, 0.4);
    }
    .stButton>button[kind="primary"]:disabled {
        background: #E5E7EB;
        color: #9CA3AF !important;
        cursor: not-allowed;
        box-shadow: none;
    }
    
    /* 次级按钮美化 */
    .stButton>button[kind="secondary"] {
        background: #FFFFFF;
        color: #374151 !important;
        border: 1px solid #D1D5DB;
        border-radius: 8px;
    }
    .stButton>button[kind="secondary"]:hover {
        background: #F9FAFB;
        border-color: #9CA3AF;
    }
    
    /* Info 提示框定制 */
    .stAlert {
        background-color: #EFF6FF !important;
        border: 1px solid #BFDBFE !important;
        color: #1E3A8A !important;
    }
    
    /* Streamlit 原生容器去边框去背景，让自定义卡片生效 */
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"] {
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
</style>
""", unsafe_allow_html=True)

# 初始化 session state
if "context_input" not in st.session_state:
    st.session_state.context_input = ""
if "feedback_input" not in st.session_state:
    st.session_state.feedback_input = ""
if "report_cache" not in st.session_state:
    st.session_state.report_cache = {}

# 从环境变量中预读取 API Key，作为后续默认值
env_api_key = LLMClient().api_key
env_model = LLMClient().model

# ================= 全局 Header & Hero 区域 =================
# 极简居中风格的 Hero 区
st.markdown("<br/>", unsafe_allow_html=True)
col_empty_left, col_hero, col_empty_right = st.columns([1, 8, 1])
with col_hero:
    # 居中的大标题与副标题 (浅色环境下的深色字)
    st.markdown("<h1 style='text-align: center; font-size: 4rem; letter-spacing: -0.04em; margin-bottom: 1rem; line-height: 1.1; margin-top: 1rem; color: #111827;'>From raw feedback to <br/><span class='linear-gradient-text'>product insights</span></h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #4B5563; font-weight: 400; font-size: 1.25rem; max-width: 600px; margin: 0 auto 3rem auto; line-height: 1.6;'>Input App Store reviews, surveys, or support tickets. Get structured PRDs, prioritized issues, and actionable themes in seconds.</h3>", unsafe_allow_html=True)
st.markdown("<br/>", unsafe_allow_html=True)

# ================= 模块 1：分析目标设定 =================
col_empty_left2, col_main, col_empty_right2 = st.columns([2, 8, 2])
with col_main:
    with st.container(border=True):
        st.markdown("<div class='step-header-container'><div class='step-badge'>1</div><h3 style='margin:0; font-size: 1.1rem; font-weight: 600;'>Set Business Context</h3></div>", unsafe_allow_html=True)
        st.caption("Tell AI about your product, target audience, and specific goals for this analysis.")
        st.markdown("<br/>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1], gap="medium")
        with col1:
            business_context = st.text_area(
                "Context details (Optional)", 
                height=120, 
                placeholder="e.g. This is a SaaS tool for designers. We just launched v2.0 and I want to know if users find the new layout confusing.",
                key="context_input",
                label_visibility="collapsed"
            )
        with col2:
            analysis_depth = st.selectbox(
                "Analysis Depth",
                options=["Quick Scan", "Standard Analysis", "Deep Dive"],
                index=1
            )

    # ================= 模块 2：导入数据源 =================
    with st.container(border=True):
        st.markdown("<div class='step-header-container'><div class='step-badge'>2</div><h3 style='margin:0; font-size: 1.1rem; font-weight: 600;'>Import Raw Feedback</h3></div>", unsafe_allow_html=True)
        st.caption("Select your data source. We support plain text, CSV/TXT files, or direct App Store scraping.")
        st.markdown("<br/>", unsafe_allow_html=True)
        
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 Text Input", "📁 File Upload", "🕸️ App Store", "🤖 Google Play", "👽 Reddit"])
        
        file_feedback = ""
        scraped_feedback = ""
        gp_feedback = ""
        reddit_feedback = ""

        with tab1:
            feedback_text = st.text_area(
                "Paste raw feedback", 
                height=250, 
                placeholder="Paste multiple user feedbacks, one per line. e.g.\n1. The homepage loads too slowly.\n2. Search results are irrelevant.\n3. Subscription is too expensive.",
                key="feedback_input"
            )

        with tab2:
            st.info("💡 Supports .csv or .txt files containing feedback content.")
            uploaded_file = st.file_uploader("Drag and drop file here", type=["csv", "txt"])
            if uploaded_file is not None:
                if uploaded_file.name.endswith('.csv'):
                    try:
                        import pandas as pd
                        df = pd.read_csv(uploaded_file)
                        file_feedback = "\n".join(df.astype(str).apply(lambda x: ' | '.join(x), axis=1).tolist())
                        st.success(f"✅ Loaded {len(df)} rows from CSV.")
                    except Exception as e:
                        st.error(f"Failed to read CSV: {e}")
                elif uploaded_file.name.endswith('.txt'):
                    file_feedback = uploaded_file.getvalue().decode("utf-8")
                    st.success("✅ Loaded TXT file.")

        with tab3:
            st.info("💡 **Apple App Store**: Just enter the App name. We'll find it and fetch real reviews.")
            st.markdown("<span style='color: #6B7280; font-size: 13px;'>Examples: WeChat, TikTok, Notion</span>", unsafe_allow_html=True)
            
            col_app, col_sort = st.columns([1, 2])
            with col_app:
                keyword_ios = st.text_input("App Name", placeholder="e.g. WeChat", key="ios_kw")
            with col_sort:
                sort_method = st.radio("Strategy", ["Helpful (Default)", "5-Star Only", "1-Star Only"], horizontal=True)
            
            if st.button("🔄 Fetch Reviews", use_container_width=True):
                if not keyword_ios:
                    st.warning("Please enter an App Name")
                else:
                    if "Helpful" in sort_method:
                        sort_param = "helpful"
                    elif "5-Star" in sort_method:
                        sort_param = "highest"
                    else:
                        sort_param = "lowest"
                        
                    with st.spinner(f"Searching and fetching reviews for [{keyword_ios}]..."):
                        from scraper import fetch_app_store_reviews
                        scraped_data = fetch_app_store_reviews(keyword_ios.strip(), sort_by=sort_param)
                        st.session_state.scraped_feedback = scraped_data
                        if "未找到" in scraped_data or "失败" in scraped_data or "错误" in scraped_data:
                            st.error(scraped_data)
                        else:
                            st.success(f"✅ Successfully fetched data.")
            
            if "scraped_feedback" in st.session_state and st.session_state.scraped_feedback:
                # 截取前 5 条作为预览，保留完整数据用于分析
                feedback_lines = st.session_state.scraped_feedback.strip().split('\n')
                preview_count = min(5, len(feedback_lines))
                preview_text = '\n'.join(feedback_lines[:preview_count])
                if len(feedback_lines) > preview_count:
                    preview_text += f"\n\n... (And {len(feedback_lines) - preview_count} more reviews. All data will be sent to AI for analysis.)"
                    
                with st.expander(f"👀 Preview fetched reviews ({preview_count} of {len(feedback_lines)})", expanded=True):
                    st.text_area("Preview (Edit to clean data)", value=preview_text, height=200)
                
                scraped_feedback = st.session_state.scraped_feedback

        with tab4:
            st.info("💡 **Google Play Store**: Enter the App Name or Package Name to fetch real Android reviews.")
            keyword_gp = st.text_input("Android App / Package Name", value="com.whatsapp", key="gp_kw", help="e.g., com.whatsapp, com.instagram.android")
            if st.button("🔄 Fetch Google Play Reviews", use_container_width=True, key="btn_gp"):
                if not keyword_gp:
                    st.warning("Please enter a valid Android App Name or Package Name.")
                else:
                    with st.spinner(f"Searching and fetching Android reviews for {keyword_gp}..."):
                        from scraper import fetch_google_play_reviews
                        real_data = fetch_google_play_reviews(keyword_gp.strip())
                        st.session_state.gp_feedback = real_data
                        if "错误" in real_data or "未找到" in real_data or "未获取" in real_data:
                            st.error(real_data)
                        else:
                            st.success("✅ Successfully fetched Google Play reviews.")
            
            if "gp_feedback" in st.session_state and st.session_state.gp_feedback:
                feedback_lines = st.session_state.gp_feedback.strip().split('\n')
                preview_count = min(5, len(feedback_lines))
                preview_text = '\n'.join(feedback_lines[:preview_count])
                if len(feedback_lines) > preview_count:
                    preview_text += f"\n\n... (And {len(feedback_lines) - preview_count} more reviews. All data will be sent to AI for analysis.)"
                    
                with st.expander(f"👀 Preview fetched reviews ({preview_count} of {len(feedback_lines)})", expanded=True):
                    st.text_area("Google Play Preview (Edit to clean data)", value=preview_text, height=200, key="gp_preview")
                gp_feedback = st.session_state.gp_feedback

        with tab5:
            st.info("💡 **Reddit**: Enter any keyword or topic. We'll search Reddit and fetch comments from the top discussions.")
            keyword_reddit = st.text_input("Topic / Keyword", value="iPhone 15 Pro Max", key="reddit_kw", help="e.g., OpenAI, iPhone 15, Figma UI update")
            
            if st.button("🔄 Search & Fetch Reddit Comments", use_container_width=True, key="btn_reddit"):
                if not keyword_reddit:
                    st.warning("Please provide a valid keyword.")
                else:
                    with st.spinner(f"Searching Reddit for '{keyword_reddit}' and fetching comments..."):
                        from scraper import fetch_reddit_reviews
                        real_data = fetch_reddit_reviews(keyword_reddit.strip())
                        st.session_state.reddit_feedback = real_data
                        if "错误" in real_data or "失败" in real_data or "未找到" in real_data:
                            st.error(real_data)
                        else:
                            st.success("✅ Successfully fetched real Reddit data.")
            
            if "reddit_feedback" in st.session_state and st.session_state.reddit_feedback:
                feedback_lines = st.session_state.reddit_feedback.strip().split('\n')
                preview_count = min(5, len(feedback_lines))
                preview_text = '\n'.join(feedback_lines[:preview_count])
                if len(feedback_lines) > preview_count:
                    preview_text += f"\n\n... (And {len(feedback_lines) - preview_count} more comments. All data will be sent to AI for analysis.)"
                    
                with st.expander(f"👀 Preview fetched comments ({preview_count} of {len(feedback_lines)})", expanded=True):
                    st.text_area("Reddit Preview (Edit to clean data)", value=preview_text, height=200, key="reddit_preview")
                reddit_feedback = st.session_state.reddit_feedback

    st.markdown("<br/>", unsafe_allow_html=True)

    # ================= 模块 3：核心执行 =================
    st.markdown("""
    <div class='cta-container'>
        <h3 style='margin:0 0 8px 0; font-size: 1.25rem; font-weight: 600;'>Ready to analyze?</h3>
        <p style='color: #A1A1AA; font-size: 14px; margin:0;'>Select the data sources you want to include in this analysis. AI will automatically clean the data, cluster themes, and generate a structured insights report.</p>
    </div>
    """, unsafe_allow_html=True)

    # ========== 数据源选择 (Data Source Selection) ==========
    st.markdown("#### Select Data Sources to Analyze")
    
    selected_feedbacks = []
    
    # 动态渲染 Checkbox
    col_cb1, col_cb2, col_cb3, col_cb4, col_cb5 = st.columns(5)
    
    if st.session_state.feedback_input.strip():
        with col_cb1:
            if st.checkbox("📝 Text Input", value=True):
                selected_feedbacks.append(st.session_state.feedback_input)
    
    if file_feedback.strip():
        with col_cb2:
            if st.checkbox("📁 File Upload", value=True):
                selected_feedbacks.append(file_feedback)
                
    if scraped_feedback.strip():
        with col_cb3:
            if st.checkbox("🕸️ App Store", value=True):
                selected_feedbacks.append(scraped_feedback)
                
    if gp_feedback.strip():
        with col_cb4:
            if st.checkbox("🤖 Google Play", value=True):
                selected_feedbacks.append(gp_feedback)
                
    if reddit_feedback.strip():
        with col_cb5:
            if st.checkbox("👽 Reddit", value=True):
                selected_feedbacks.append(reddit_feedback)

    # 拼接最终反馈文本
    final_feedback = "\n".join(selected_feedbacks).strip()
    
    # 限制总文本长度，避免触发大模型 Token 限制或 503 拒绝服务
    MAX_CHARS = 15000
    if len(final_feedback) > MAX_CHARS:
        st.warning(f"⚠️ 抓取到的数据量过大 ({len(final_feedback)} 字符)。为了防止大模型 API 拒绝请求，已自动截断至前 {MAX_CHARS} 个字符。建议您每次只测试 1-2 个渠道。")
        final_feedback = final_feedback[:MAX_CHARS] + "\n...[数据过多已截断]..."

    # 根据输入状态决定按钮是否可用 (Streamlit 的 disabled 属性)
    is_ready = bool(final_feedback)

    if not is_ready:
        st.markdown("<p style='text-align:center; color:#EF4444; font-size:13px; margin-top:16px;'>⚠️ Please import at least one user feedback in Step 2 to enable analysis.</p>", unsafe_allow_html=True)

    # 用一个居中的列来包裹主按钮，避免其撑满整个屏幕宽度，看起来更像 SaaS CTA
    _, col_btn, _ = st.columns([1, 2, 1])
    with col_btn:
        start_btn = st.button("✨ Generate Insights Report", type="primary", use_container_width=True, disabled=not is_ready)

    if start_btn:
        # 计算缓存 Key（使用当前配置项进行哈希）
        cache_str = f"{env_api_key}_{env_model}_{st.session_state.context_input}_{final_feedback}_{analysis_depth}"
        cache_key = hashlib.md5(cache_str.encode('utf-8')).hexdigest()
        
        st.markdown("<br/>", unsafe_allow_html=True)
        st.markdown("### 📊 分析结果")
        
        final_report = ""
        
        # 检查是否命中缓存
        if cache_key in st.session_state.report_cache:
            st.success("⚡️ 已命中缓存，秒速加载结果！")
            final_report = st.session_state.report_cache[cache_key]
            st.markdown(final_report)
        else:
            thinking_placeholder = st.empty()
            
            def on_thinking():
                thinking_placeholder.info("🤔 DeepSeek 正在深度思考并处理数据...")
                
            def on_thinking_end():
                thinking_placeholder.empty()

            with st.spinner("🧠 AI 正在准备分析任务，请稍候..."):
                # 1. 准备 Prompt
                prompt = build_feedback_analysis_prompt(
                    business_context=st.session_state.context_input,
                    feedback_text=final_feedback,
                    analysis_depth=analysis_depth
                )
                
                # 2. 调用 LLM 客户端
                client = LLMClient(api_key=env_api_key)
                stream = client.analyze_feedback_stream(
                    prompt, 
                    on_thinking=on_thinking, 
                    on_thinking_end=on_thinking_end
                )
                
            # 3. 渲染流式 Markdown
            final_report = st.write_stream(stream)
            
            # 如果没有出现报错，则存入缓存
            if not final_report.startswith("错误：") and not final_report.startswith("API 请求失败"):
                st.session_state.report_cache[cache_key] = final_report

        # 提供下载按钮
        if final_report and not final_report.startswith("错误：") and not final_report.startswith("API 请求失败"):
            st.markdown("---")
            st.markdown("#### 📥 导出报告 (Export Report)")
            
            col_dl1, col_dl2 = st.columns(2)
            
            with col_dl1:
                st.download_button(
                    label="📄 导出 Markdown",
                    data=final_report,
                    file_name="InsightPilot_CCR_Analysis_Report.md",
                    mime="text/markdown",
                    type="secondary",
                    use_container_width=True
                )
                
            with col_dl2:
                # 为了确保 HTML 组件高度足够显示，增加高度，并且去除可能的 iframe 滚动条
                import streamlit.components.v1 as components
                import base64
                
                # 安全地编码 markdown 避免转义字符问题
                safe_md = final_report.replace('`', '\\`').replace('$', '\\$')
                
                components.html(
                    f"""
                    <style>
                    body {{ margin: 0; padding: 0; }}
                    button {{
                        width: 100%;
                        background: #FFFFFF;
                        color: #374151;
                        border: 1px solid #D1D5DB;
                        border-radius: 8px;
                        padding: 8px 16px;
                        font-family: 'Inter', sans-serif;
                        font-weight: 400;
                        font-size: 15px;
                        cursor: pointer;
                        box-sizing: border-box;
                        transition: all 0.2s;
                        height: 42px;
                    }}
                    button:hover {{
                        background: #F9FAFB;
                        border-color: #9CA3AF;
                    }}
                    </style>
                    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
                    <script>
                    function printReport() {{
                        try {{
                            const rawMd = `{safe_md}`;
                            const content = marked.parse(rawMd);
                            const printWindow = window.open('', '_blank');
                            printWindow.document.write('<html><head><title>InsightPilot Report</title>');
                            printWindow.document.write('<style>');
                            printWindow.document.write('body {{ font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; padding: 40px; color: #111827; line-height: 1.6; }}');
                            printWindow.document.write('h1, h2, h3 {{ color: #1f2937; border-bottom: 1px solid #e5e7eb; padding-bottom: 8px; margin-top: 24px; }}');
                            printWindow.document.write('table {{ border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14px; }}');
                            printWindow.document.write('th, td {{ border: 1px solid #d1d5db; padding: 12px; text-align: left; }}');
                            printWindow.document.write('th {{ background-color: #f3f4f6; font-weight: 600; }}');
                            printWindow.document.write('</style>');
                            printWindow.document.write('</head><body>');
                            printWindow.document.write(content);
                            printWindow.document.write('</body></html>');
                            printWindow.document.close();
                            printWindow.focus();
                            setTimeout(() => {{
                                printWindow.print();
                                printWindow.close();
                            }}, 500);
                        }} catch (e) {{
                            alert("导出失败，请重试");
                            console.error(e);
                        }}
                    }}
                    </script>
                    <button onclick="printReport()">🖨️ 保存为 PDF (Print)</button>
                    """,
                    height=50,
                    scrolling=False
                )
