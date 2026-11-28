import streamlit as st 
# --- 1. ログイン画面の定義 --- 
def render_login() -> None:
    st.title("🔒 ログイン") 
    password = st.text_input("パスワードを入力してください", type="password")
    
    if st.button("ログイン"):
        # Secretsの「password」または「PASSWORD」のどちらで設定していても動くようにしています
        correct_pw = st.secrets.get("password") or st.secrets.get("PASSWORD")
        if correct_pw and password == correct_pw:
            st.session_state["authenticated"] = True
            st.rerun() 
        else: 
            st.error("パスワードが違います") 
            
# --- 2. ホーム画面の定義 --- 
def render_home() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background-color: #edf4e8;
                background-image:
                    radial-gradient(ellipse at 18% 20%, rgba(255, 255, 255, 0.55), transparent 60%),
                    radial-gradient(ellipse at 82% 78%, rgba(194, 215, 178, 0.2), transparent 55%),
                    repeating-linear-gradient(
                        45deg,
                        rgba(89, 105, 66, 0.07) 0,
                        rgba(89, 105, 66, 0.07) 1px, 
                        transparent 1px,
                        transparent 5px 
                    ), 
                    repeating-linear-gradient( 
                        -45deg,
                        rgba(89, 105, 66, 0.045) 0,
                        rgba(89, 105, 66, 0.045) 1px,
                        transparent 1px,
                        transparent 7px 
                    ), 
                    radial-gradient(
                        rgba(89, 105, 66, 0.09) 0.65px, 
                        transparent 0.95px 
                    );
                background-size: auto, auto, 10px 10px, 14px 14px, 4px 4px; 
            }
        </style> 
        """,
        unsafe_allow_html=True,
    ) 
    st.markdown(
        """
        <h2 style='color:brown;'>植物管理アプリへようこそ！</h2>
        <p style='font-size:0.9rem;'>Welcome to botanical organization app.！</p>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <h1 style="
            color: #628b45;
            font-family: 'Trebuchet MS', 'Comic Sans MS', cursive;
            font-size: 4rem;
            font-weight: 700;
            text-align: center;
            text-shadow: 2px 3px 0 #e8d7c2;
            margin-bottom: 0;
        ">🌱 MyGarden 🌱</h1>
        <p style="
            color: #4a2c1a;
            font-size: 1.2rem;
            text-align: center;
            margin-top: 0;
        ">【植物管理アプリ】</p>
        """,
        unsafe_allow_html=True,
    
    ) 
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image("Garden.jpg") 
        
# --- 3. 認証状態によって表示するページを完全に切り替える --- 
if not st.session_state.get("authenticated", False):
    # ログイン前は「ログイン画面」だけを登録する（他のページには一切アクセス不可）
    login_page = st.Page(render_login, title="ログイン", default=True)
    current_page = st.navigation([login_page], position="hidden")
    current_page.run()
else:
    # ログイン後のみスタイルと全メニューを表示する 
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] > div:first-child {
                background-color: #5f4936;
            }
            [data-testid="stSidebar"] * { 
                color: #fff4e6 !important;
            }
            .stApp h1 {
                color: #315d34 !important;
                text-shadow:
                    2px 3px 0 rgba(232, 215, 194, 0.9),
                    0 5px 10px rgba(67, 83, 49, 0.22); 
                letter-spacing: 0.03em;
            }
        </style> 
        """,
        unsafe_allow_html=True,
    )
    
    index_page = st.Page(render_home, title="index", default=True)
    calendar_page = st.Page("pages/calendar.py", title="calendar")
    year_over_year_page = st.Page("pages/year_over_year.py", title="year over year")
    registering_page = st.Page("pages/registering.py", title="registering")
    search_page = st.Page("pages/search.py", title="search")
    history_page = st.Page("pages/history.py", title="history") 
    
    page_order = [
        index_page,
        calendar_page,
        year_over_year_page,
        registering_page,
        search_page,
        history_page,
    ]
    current_page = st.navigation(page_order, position="hidden")
    
    with st.sidebar: 
        st.page_link(index_page, label="index / ホーム", icon="🏠")
        st.page_link(calendar_page, label="calendar / 日記帳", icon="📅")
        st.page_link( 
            year_over_year_page, 
            label="year over year / 5年分の比較一覧",
            icon="📅",
        )
        st.page_link(registering_page, label="registering / データ登録", icon="🔍")
        st.page_link(search_page, label="search / 植物検索", icon="🔍")
        st.page_link(history_page, label="history / 検索履歴", icon="🕘") 
        
    current_page.run()
