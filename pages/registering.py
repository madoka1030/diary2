from pathlib import Path

import openpyxl
import streamlit as st

EXCEL_PATH = Path(__file__).with_name("data.xlsx")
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

if not EXCEL_PATH.exists():
    st.error(f"{EXCEL_PATH.name} が見つかりません。")
    st.stop()

try:
    workbook = openpyxl.load_workbook(EXCEL_PATH)
    sheet = workbook.worksheets[0]
    headers = [
        str(cell.value).strip()
        if cell.value is not None
        else f"項目{cell.column}"
        for cell in sheet[2]
    ]

    if not any(headers):
        st.error("2行目に項目名がありません。")
        st.stop()

    with st.form("excel_register_form", clear_on_submit=True):
        values = {}

        for index, header in enumerate(headers, start=1):
            if not header:
                continue
            values[index] = st.text_input(header)

        submitted = st.form_submit_button("登録する", type="primary")

    if submitted:
        row = [
            values.get(index, "")
            for index in range(1, sheet.max_column + 1)
        ]

        if not any(str(value).strip() for value in row):
            st.warning("登録する内容を1つ以上入力してください。")
        else:
            sheet.append(row)
            workbook.save(EXCEL_PATH)

            st.success(
                f"データを登録しました。保存先: {EXCEL_PATH.resolve()}"
            )

except PermissionError:
    st.error("Excelファイルが開かれているため、保存できません。ファイルを閉じて再実行してください。")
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
