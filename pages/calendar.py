import json
import math
from datetime import date, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import BadZipFile

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
import streamlit as st

st.set_page_config(
    page_title="日記帳",
    page_icon="📅",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f5efe6;
        }
        [data-testid="stSidebar"] > div:first-child {
            background-color: #5f4936;
        }
        [data-testid="stSidebar"] * {
            color: #fff4e6 !important;
        }
        .st-key-calendar_title_row h1 {
            white-space: nowrap;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

CALENDAR_PATH = Path(__file__).with_name("calendar.xlsx")
DATA_PATH = Path(__file__).with_name("data.xlsx")
LOCATION_PATH = Path(__file__).with_name("calendar_location.json")
WATERING_IMAGE_PATH = Path(__file__).resolve().parent.parent / "watering.jpg"
HEADERS = ("対象日", "対象（植物など）", "作業・予定", "メモ")
WEATHER_CODES = {
    0: "快晴",
    1: "主に晴れ",
    2: "一部曇り",
    3: "曇り",
    45: "霧",
    48: "着氷性の霧",
    51: "弱い霧雨",
    53: "霧雨",
    55: "強い霧雨",
    56: "弱い着氷性の霧雨",
    57: "強い着氷性の霧雨",
    61: "弱い雨",
    63: "雨",
    65: "強い雨",
    66: "弱い凍雨",
    67: "強い凍雨",
    71: "弱い雪",
    73: "雪",
    75: "強い雪",
    77: "雪粒",
    80: "弱いにわか雨",
    81: "にわか雨",
    82: "強いにわか雨",
    85: "弱いにわか雪",
    86: "強いにわか雪",
    95: "雷雨",
    96: "雹を伴う雷雨",
    99: "強い雹を伴う雷雨",
}


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_weather(
    latitude: float,
    longitude: float,
) -> dict[str, dict[str, object]]:
    params = urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max"
            ),
            "timezone": "auto",
            "forecast_days": 16,
        }
    )
    with urlopen(
        f"https://api.open-meteo.com/v1/forecast?{params}",
        timeout=10,
    ) as response:
        forecast = json.load(response)

    daily = forecast["daily"]
    return {
        forecast_date: {
            "weather_code": daily["weather_code"][day_index],
            "temperature_max": daily["temperature_2m_max"][day_index],
            "temperature_min": daily["temperature_2m_min"][day_index],
            "precipitation_probability": daily[
                "precipitation_probability_max"
            ][day_index],
        }
        for day_index, forecast_date in enumerate(daily["time"])
    }


def format_weather_value(value: object, unit: str) -> str:
    if value is None:
        return "データなし"
    return f"{value}{unit}"


def parse_temperature_threshold(value: object) -> float | None:
    if value is None:
        return None

    text = (
        str(value)
        .replace("℃", "")
        .replace("°C", "")
        .replace("°c", "")
        .replace("度", "")
        .strip()
    )
    if not text:
        return None

    try:
        temperature = float(text)
    except ValueError:
        return None
    return temperature if math.isfinite(temperature) else None


def load_plant_temperature_limits(
) -> tuple[list[tuple[str, float | None, float | None]], list[str]]:
    workbook = openpyxl.load_workbook(DATA_PATH, read_only=True, data_only=True)
    try:
        sheet = workbook.worksheets[0]
        headers = [cell.value for cell in sheet[2]]
        try:
            name_column = headers.index("種類")
            minimum_column = headers.index("最低気温")
            maximum_column = headers.index("最高気温")
        except ValueError as error:
            raise ValueError("植物データの項目名が正しくありません。") from error

        plant_limits = []
        invalid_thresholds = []
        for row in sheet.iter_rows(min_row=3, values_only=True):
            name_value = row[name_column] if name_column < len(row) else None
            if name_value is None or not str(name_value).strip():
                continue

            name = str(name_value).strip()
            minimum_value = (
                row[minimum_column] if minimum_column < len(row) else None
            )
            maximum_value = (
                row[maximum_column] if maximum_column < len(row) else None
            )
            minimum = parse_temperature_threshold(minimum_value)
            maximum = parse_temperature_threshold(maximum_value)
            if minimum_value is not None and str(minimum_value).strip() and minimum is None:
                invalid_thresholds.append(f"{name}（最低気温）")
            if maximum_value is not None and str(maximum_value).strip() and maximum is None:
                invalid_thresholds.append(f"{name}（最高気温）")
            plant_limits.append((name, minimum, maximum))

        return plant_limits, invalid_thresholds
    finally:
        workbook.close()


def load_saved_coordinates() -> tuple[str, str]:
    if not LOCATION_PATH.exists():
        return "", ""

    try:
        coordinates = json.loads(LOCATION_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        st.error(f"保存した緯度・経度を読み込めませんでした: {error}")
        st.stop()

    if not isinstance(coordinates, dict):
        st.error("保存した緯度・経度の形式が正しくありません。")
        st.stop()

    latitude = coordinates.get("latitude", "")
    longitude = coordinates.get("longitude", "")
    if not isinstance(latitude, str) or not isinstance(longitude, str):
        st.error("保存した緯度・経度の形式が正しくありません。")
        st.stop()

    return latitude, longitude


with st.container(key="calendar_title_row"):
    title_column, _, image_column = st.columns(
        [3, 3.5, 1.5],
        gap="small",
        vertical_alignment="center",
    )
    with title_column:
        st.title("日記帳")
    with image_column:
        st.image(WATERING_IMAGE_PATH, width=170)

st.caption("今年から5年分の植物のお手入れや予定を記録できます。")
st.page_link(
    "pages/year_over_year.py",
    label="5年分の比較一覧を見る",
    icon="📊",
)

today = date.today()
years = list(range(today.year, today.year + 5))
selected_year = st.selectbox("表示する年", years)

try:
    if CALENDAR_PATH.exists():
        workbook = openpyxl.load_workbook(CALENDAR_PATH)
        sheet = workbook.active
        existing_headers = tuple(
            sheet.cell(row=1, column=column).value
            for column in range(1, len(HEADERS) + 1)
        )
        if existing_headers != HEADERS:
            st.error("カレンダーの記録ファイルの項目が正しくありません。")
            st.stop()
    else:
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "カレンダー記録"
        sheet.append(HEADERS)
except Exception as error:
    st.error(f"カレンダーの記録を読み込めませんでした: {error}")
    st.stop()

date_column, latitude_column, longitude_column = st.columns([2, 1, 1])
saved_latitude, saved_longitude = load_saved_coordinates()
with date_column:
    target_date = st.date_input(
        "対象日",
        value=today if selected_year == today.year else date(selected_year, 1, 1),
        min_value=date(selected_year, 1, 1),
        max_value=date(selected_year, 12, 31),
        key=f"calendar_date_{selected_year}",
    )
with latitude_column:
    latitude_text = st.text_input(
        "緯度",
        placeholder="例: 35.6812",
        value=saved_latitude,
        key="calendar_latitude",
    )
with longitude_column:
    longitude_text = st.text_input(
        "経度",
        placeholder="例: 139.7671",
        value=saved_longitude,
        key="calendar_longitude",
    )

location_save_failed = False
if (latitude_text, longitude_text) != (saved_latitude, saved_longitude):
    try:
        LOCATION_PATH.write_text(
            json.dumps(
                {"latitude": latitude_text, "longitude": longitude_text},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except OSError as error:
        location_save_failed = True
        st.error(f"緯度・経度を保存できませんでした: {error}")

if not location_save_failed:
    st.caption(
        "緯度・経度は自動保存され、次回も利用できます。"
        "入力欄からいつでも変更できます。"
    )

st.markdown("#### 対象日の天気予報")
weather: dict[str, object] | None = None
if not latitude_text.strip() and not longitude_text.strip():
    st.info("天気を表示するには、緯度と経度を入力してください。")
elif not latitude_text.strip() or not longitude_text.strip():
    st.warning("緯度と経度の両方を入力してください。")
else:
    try:
        latitude = float(latitude_text)
        longitude = float(longitude_text)
    except ValueError:
        st.error("緯度と経度は数値で入力してください。")
    else:
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            st.error("緯度は -90〜90、経度は -180〜180 の範囲で入力してください。")
        else:
            try:
                with st.spinner("Open-Meteoから天気予報を取得しています..."):
                    forecast_by_date = fetch_weather(latitude, longitude)
                weather = forecast_by_date.get(target_date.isoformat())
            except HTTPError as error:
                st.error(
                    f"Open-Meteo APIがエラーを返しました "
                    f"(HTTP {error.code}): {error.reason}"
                )
            except URLError as error:
                st.error(f"Open-Meteo APIに接続できませんでした: {error.reason}")
            except TimeoutError:
                st.error("Open-Meteo APIへの接続がタイムアウトしました。")
            except (KeyError, IndexError, TypeError, ValueError) as error:
                st.error(f"天気予報の応答を読み取れませんでした: {error}")
            else:
                if weather is None:
                    st.info(
                        "選択日は予報期間外です。Forecast APIで取得できるのは"
                        "今日から最大16日先までです。"
                    )
                else:
                    weather_code = weather["weather_code"]
                    if weather_code is None:
                        weather_description = "データなし"
                    else:
                        code = int(weather_code)
                        weather_description = WEATHER_CODES.get(
                            code,
                            f"不明（WMOコード: {code}）",
                        )

                    weather_columns = st.columns(4)
                    weather_columns[0].metric("天気", weather_description)
                    weather_columns[1].metric(
                        "最高気温",
                        format_weather_value(weather["temperature_max"], " °C"),
                    )
                    weather_columns[2].metric(
                        "最低気温",
                        format_weather_value(weather["temperature_min"], " °C"),
                    )
                    weather_columns[3].metric(
                        "最大降水確率",
                        format_weather_value(
                            weather["precipitation_probability"],
                            "%",
                        ),
                    )
st.caption("天気予報データ: [Open-Meteo](https://open-meteo.com/)")

st.subheader("気温条件に該当する植物")
if weather is None:
    st.info("天気予報を取得できないため、気温の判定はできません。")
else:
    try:
        plant_limits, invalid_thresholds = load_plant_temperature_limits()
    except (OSError, ValueError, BadZipFile, InvalidFileException) as error:
        st.error(f"植物データの気温項目を読み込めませんでした: {error}")
    else:
        minimum_value = weather["temperature_min"]
        maximum_value = weather["temperature_max"]
        minimum_temperature = (
            float(minimum_value)
            if isinstance(minimum_value, (int, float))
            and math.isfinite(float(minimum_value))
            else None
        )
        maximum_temperature = (
            float(maximum_value)
            if isinstance(maximum_value, (int, float))
            and math.isfinite(float(maximum_value))
            else None
        )

        plants_below_minimum = [
            name
            for name, minimum, _ in plant_limits
            if minimum_temperature is not None
            and minimum is not None
            and minimum_temperature < minimum
        ]
        plants_above_maximum = [
            name
            for name, _, maximum in plant_limits
            if maximum_temperature is not None
            and maximum is not None
            and maximum_temperature > maximum
        ]

        if invalid_thresholds:
            st.warning(
                "気温を数値として読み取れないため判定から除外しました: "
                + "、".join(invalid_thresholds)
            )

        minimum_result = (
            "、".join(plants_below_minimum) or "該当なし"
            if minimum_temperature is not None
            else "判定できません（最低気温データなし）"
        )
        maximum_result = (
            "、".join(plants_above_maximum) or "該当なし"
            if maximum_temperature is not None
            else "判定できません（最高気温データなし）"
        )
        st.markdown("**該当する植物名**")
        st.text(
            (
                f"データの最低気温を下回る: {minimum_result}\n"
                f"データの最高気温を上回る: {maximum_result}"
            )
        )

with st.form("calendar_entry_form", clear_on_submit=True):
    target = st.text_input("対象（植物など）", placeholder="例：ミニトマト")
    activity = st.text_input("作業・予定", placeholder="例：種まき、水やり")
    memo = st.text_area("メモ")
    submitted = st.form_submit_button("記録する")

if submitted:
    if not target.strip() or not activity.strip():
        st.warning("「対象」と「作業・予定」を入力してください。")
    else:
        sheet.append(
            [
                target_date,
                target.strip(),
                activity.strip(),
                memo.strip(),
            ]
        )
        try:
            workbook.save(CALENDAR_PATH)
        except PermissionError:
            st.error("カレンダー記録ファイルが開かれているため保存できません。閉じてから再実行してください。")
        except Exception as error:
            st.error(f"カレンダーを保存できませんでした: {error}")
        else:
            st.session_state["calendar_save_message"] = "カレンダーに記録しました。"
            st.rerun()

if "calendar_save_message" in st.session_state:
    st.success(st.session_state.pop("calendar_save_message"))

records = []
for row in sheet.iter_rows(min_row=2, values_only=True):
    if not row or row[0] is None:
        continue

    record_date = row[0]
    if isinstance(record_date, datetime):
        parsed_date = record_date.date()
    elif isinstance(record_date, date):
        parsed_date = record_date
    else:
        try:
            parsed_date = date.fromisoformat(str(record_date))
        except ValueError:
            continue

    if parsed_date.year == selected_year:
        records.append(
            {
                "対象日": parsed_date.isoformat(),
                "対象（植物など）": row[1] or "",
                "作業・予定": row[2] or "",
                "メモ": row[3] or "",
            }
        )

records.sort(key=lambda record: record["対象日"])
st.subheader(f"{selected_year}年の記録")
if records:
    st.dataframe(records, width="stretch", hide_index=True)
else:
    st.info("この年の記録はまだありません。")