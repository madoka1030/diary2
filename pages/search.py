from pathlib import Path

import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="データ検索",
    page_icon="🔍",
    layout="wide",
)

ippuku_image_path = Path(__file__).resolve().parent.parent / "ippuku.jpg"
hatena_image_path = Path(__file__).resolve().parent.parent / "hatena.jpg"
with st.container(key="search_title_row"):
    title_column, _, image_column = st.columns(
        [3, 2.5, 4.5],
        gap="small",
        vertical_alignment="center",
    )
    with title_column:
        st.title("植物検索")
    with image_column:
        ippuku_column, hatena_column = st.columns(2, gap="small")
        with ippuku_column:
            st.image(ippuku_image_path, width=150)
        with hatena_column:
            st.image(hatena_image_path, width=150)

gas_url = st.secrets.get("GAS_URL")
if not gas_url:
    st.error("SecretsにGAS＿URLが設定されていません。")
    st.stop()

try:
    response = requests.get(gas_url)
    response.raise_for_status()
    all_rows = response.json()

    headers = [str(val).strip() for val in all_rows[1]]
    data_rows = all_rows[2:]
    df = pd.DataFrame(data_rows, columns=headers)
except Exception as error:
    st.error(f"Googleスプレッドシートを読み込めませんでした:{error}")
    st.stop()

search_value = st.text_input(
    "検索する内容",
    placeholder="登録した内容を入力",
).strip()

if not search_value:
    st.info("検索する内容を入力してください。")
else:
    matches = df.astype("string").apply(
        lambda column: column.str.contains(
            search_value,
            case=False,
            regex=False,
            na=False,
        )
    ).any(axis=1)
    result = df.loc[matches]

    if result.empty:
        st.warning(f"「{search_value}」に一致する行はありません。")
    else:
        st.success(f"{len(result)}件見つかりました")
        st.dataframe(result, use_container_width=True, hide_index=True)

        csv = result.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="検索結果をCSVでダウンロード",
            data=csv,
            file_name="search_result.csv",
            mime="text/csv",
        )

st.markdown(
    """
    <style>
        .st-key-search_title_row h1 {
            white-space: nowrap;
        }
        .stApp {
            background-color: #edf4e8;
            
                    }
        [data-testid="stSidebar"] > div:first-child {
            background-color: #5f4936;
        }
        [data-testid="stSidebar"] * {
            color: #fff4e6 !important;
        }
       
    </style>
    """,
    unsafe_allow_html=True,
)
