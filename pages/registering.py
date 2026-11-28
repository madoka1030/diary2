from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

PLANT_IMAGE_PATH = Path(__file__).resolve().parent.parent / "plant.jpg"

st.set_page_config(page_title="植物データ登録", layout="wide")
with st.container(key="registering_title_row"):
    title_column, _, image_column = st.columns(
        [3, 3.5, 1.5],
        gap="small",
        vertical_alignment="center",
    )
    with title_column:
        st.title("植物データ登録")
    with image_column:
        st.image(PLANT_IMAGE_PATH, width=170)

st.markdown(
    """
    <style>
        .st-key-registering_title_row h1 {
            white-space: nowrap;
        }
        [data-testid="stSidebar"] > div:first-child {
            background-color: #5f4936;
        }
        [data-testid="stSidebar"] * {
            color: #fff4e6 !important;
        }
        [data-testid="stFormSubmitButton"] button {
            background-color: #628b45;
            border-color: #628b45;
            color: white;
            font-weight: 600;
        }
        [data-testid="stFormSubmitButton"] button:hover {
            background-color: #4f7338;
            border-color: #4f7338;
            color: white;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    conn = st.connection("gsheets", type=GSheetsConnection)
    raw_df = conn.read(header=None, ttl=0)

    if len(raw_df) < 2:
        st.error("スプレッドシートの2行目に項目名がありません。")
        st.stop()

    header_row = raw_df.iloc[1]
    headers = [
        str(val).strip() if pd.notna(val) and str(val).strip() != "" else f"項目{col_idx + 1}"
        for col_idx, val in enumerate(header_row)
    ]
    
    if not any(headers):
        st.error("2行目に項目名がありません。")
        st.stop()

    with st.form("excel_register_form", clear_on_submit=True):
        values = {}

        for index, header in enumerate(headers):
            if not header:
                continue
            values[index] = st.text_input(header)

        submitted = st.form_submit_button("登録する", type="primary")

    if submitted:
        row = [
            values.get(index, "")
            for index in range(len(headers))
        ]

        if not any(str(value).strip() for value in row):
            st.warning("登録する内容を1つ以上入力してください。")
        else:
            new_row_df = pd.DataFrame([row], columns=raw_df.columns)
            updated_df = pd.concat([raw_df, new_row_df], ignore_index=True)
            conn.update(data=updated_df)
                                   
            st.success("Googleスプレッドシートにデータを登録しました！")

except Exception as error:
    st.error(f"処理中にエラーが発生しました: {error}")

st.markdown("---")

st.page_link(
    "pages/search.py",
    label="植物検索ページへ",
    icon="🔍",
    use_container_width=True,
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #edf4e8;
            
                    }
       
    </style>
    """,
    unsafe_allow_html=True,
)
