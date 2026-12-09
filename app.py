"""GameEdu: knowledge base and assessment interface."""

import streamlit as st
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from db import (
    get_assessment_details,
    get_engine,
    get_statistics,
    initialize_database,
    list_assessments,
    list_components,
    list_educational_content,
    remove_component,
    save_assessment,
    save_component,
    save_educational_content,
)
from scoring import CRITERIA, get_match_level


st.set_page_config(page_title="GameEdu", page_icon="🎮", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background: #f5f7fb;
    }
    [data-testid="stMain"] {
        color: #1f2937;
    }
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] p,
    [data-testid="stMain"] li,
    [data-testid="stMain"] label,
    [data-testid="stMain"] [data-testid="stMarkdownContainer"],
    [data-testid="stMain"] [data-testid="stCaptionContainer"],
    [data-testid="stMain"] [data-testid="stWidgetLabel"],
    [data-testid="stMain"] [data-testid="stExpander"] summary {
        color: #1f2937;
    }
    [data-testid="stMain"] input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),
    [data-testid="stMain"] textarea {
        color: #111827;
        -webkit-text-fill-color: #111827;
        background-color: #ffffff;
        border-color: #cbd5e1;
        caret-color: #4f46e5;
    }
    [data-testid="stMain"] input::placeholder,
    [data-testid="stMain"] textarea::placeholder {
        color: #6b7280;
        -webkit-text-fill-color: #6b7280;
        opacity: 1;
    }
    [data-testid="stMain"] [data-baseweb="select"] > div {
        color: #111827;
        background-color: #ffffff;
        border-color: #cbd5e1;
    }
    [data-testid="stMain"] [role="listbox"] {
        color: #111827;
        background-color: #ffffff;
    }
    [data-testid="stMain"] [role="option"] {
        color: #111827;
    }
    [data-testid="stMain"] [role="option"]:hover {
        background-color: #eef2ff;
    }
    [data-testid="stMain"] [data-baseweb="select"] *,
    [data-testid="stMain"] [data-baseweb="input"] * {
        color: #111827;
    }
    [data-testid="stMain"] div.stButton > button[kind="secondary"] {
        color: #1f2937;
        background: #ffffff;
        border: 1px solid #d1d5db;
    }
    [data-testid="stMain"] div.stButton > button[kind="primary"],
    [data-testid="stMain"] div.stFormSubmitButton > button[kind="primary"] {
        color: #ffffff;
    }
    [data-testid="stSidebar"] {
        background: #111827;
        border-right: 1px solid #253044;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
        color: #d7deeb;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #9ca3af;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label,
    [data-testid="stSidebar"] [data-testid="stRadio"] p,
    [data-testid="stSidebar"] [data-testid="stRadio"] span {
        color: #e5e7eb;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2 {
        color: #ffffff;
    }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e6eaf1;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(20, 32, 54, 0.04);
    }
    [data-testid="stMetricValue"] {
        color: #4f46e5;
    }
    [data-testid="stForm"],
    [data-testid="stExpander"] {
        background: #ffffff;
        border: 1px solid #e6eaf1;
        border-radius: 12px;
    }
    div.stButton > button[kind="primary"],
    div.stFormSubmitButton > button[kind="primary"] {
        border-radius: 9px;
        font-weight: 600;
    }
    .gameedu-hero {
        padding: 28px 32px;
        margin: 8px 0 24px;
        border-radius: 18px;
        color: #ffffff;
        background: linear-gradient(120deg, #312e81 0%, #4f46e5 55%, #7c3aed 100%);
        box-shadow: 0 12px 30px rgba(79, 70, 229, 0.16);
    }
    .gameedu-hero h1 {
        color: #ffffff;
        font-size: 2rem;
        margin: 0 0 8px;
    }
    .gameedu-hero p {
        color: #e0e7ff;
        margin: 0;
        font-size: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    engine = get_engine()
    initialize_database(engine)
except SQLAlchemyError as error:
    st.error(f"Не вдалося підключитися до бази даних: {error}")
    st.stop()


def show_component_management() -> None:
    st.subheader("Ігрові компоненти")
    components = list_components(engine)
    categories = ["Усі категорії"] + sorted({item["category"] for item in components})
    category = st.selectbox("Фільтр за категорією", categories)
    shown = components if category == "Усі категорії" else [
        item for item in components if item["category"] == category
    ]
    st.dataframe(
        [
            {
                "Назва": item["name"],
                "Категорія": item["category"],
                "Опис": item["description"],
                "Призначення": item["purpose"],
                "Навчальний ефект": item["learning_effect"],
            }
            for item in shown
        ],
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("Додати ігровий компонент"):
        with st.form("add_component"):
            name = st.text_input("Назва")
            component_category = st.text_input("Категорія")
            description = st.text_area("Опис")
            purpose = st.text_area("Призначення")
            learning_effect = st.text_area("Навчальний ефект")
            submitted = st.form_submit_button("Додати компонент")
        if submitted:
            try:
                save_component(
                    engine,
                    {
                        "name": name,
                        "category": component_category,
                        "description": description,
                        "purpose": purpose,
                        "learning_effect": learning_effect,
                    },
                )
                st.success("Компонент додано.")
                st.rerun()
            except (ValueError, IntegrityError) as error:
                st.error(f"Не вдалося додати компонент: {error}")

    if components:
        choices = {f'{item["name"]} ({item["category"]})': item for item in components}
        selected_label = st.selectbox("Компонент для редагування або видалення", list(choices))
        selected = choices[selected_label]
        with st.expander("Редагувати компонент"):
            with st.form("edit_component"):
                name = st.text_input("Назва", value=selected["name"])
                component_category = st.text_input("Категорія", value=selected["category"])
                description = st.text_area("Опис", value=selected["description"])
                purpose = st.text_area("Призначення", value=selected["purpose"])
                learning_effect = st.text_area(
                    "Навчальний ефект", value=selected["learning_effect"]
                )
                submitted = st.form_submit_button("Зберегти зміни")
            if submitted:
                try:
                    save_component(
                        engine,
                        {
                            "name": name,
                            "category": component_category,
                            "description": description,
                            "purpose": purpose,
                            "learning_effect": learning_effect,
                        },
                        selected["id"],
                    )
                    st.success("Зміни збережено.")
                    st.rerun()
                except (ValueError, IntegrityError) as error:
                    st.error(f"Не вдалося зберегти зміни: {error}")
        if st.button("Видалити вибраний компонент", type="secondary"):
            try:
                remove_component(engine, selected["id"])
                st.success("Компонент видалено.")
                st.rerun()
            except IntegrityError:
                st.error("Компонент використовується в історії оцінювань і не може бути видалений.")
            except SQLAlchemyError as error:
                st.error(f"Не вдалося видалити компонент: {error}")


def show_education_management() -> None:
    st.subheader("Освітній контент")
    content = list_educational_content(engine)
    st.dataframe(
        [
            {
                "Дисципліна": item["discipline"],
                "Тема": item["topic"],
                "Опис": item["description"],
                "Тип діяльності": item["activity_type"],
                "Складність": item["difficulty"],
                "Навчальна мета": item["learning_goal"],
            }
            for item in content
        ],
        use_container_width=True,
        hide_index=True,
    )
    with st.expander("Додати навчальну тему"):
        with st.form("add_content"):
            discipline = st.text_input("Дисципліна")
            topic = st.text_input("Тема")
            description = st.text_area("Опис")
            activity_type = st.text_input("Тип навчальної діяльності")
            difficulty = st.slider("Рівень складності", min_value=1, max_value=5, value=3)
            learning_goal = st.text_area("Навчальна мета")
            submitted = st.form_submit_button("Додати тему")
        if submitted:
            try:
                save_educational_content(
                    engine,
                    {
                        "discipline": discipline,
                        "topic": topic,
                        "description": description,
                        "activity_type": activity_type,
                        "difficulty": difficulty,
                        "learning_goal": learning_goal,
                    },
                )
                st.success("Навчальну тему додано.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))

    if content:
        choices = {
            f'{item["discipline"]} — {item["topic"]}': item for item in content
        }
        selected_label = st.selectbox("Тема для редагування", list(choices))
        selected = choices[selected_label]
        with st.expander("Редагувати навчальну тему"):
            with st.form("edit_content"):
                discipline = st.text_input("Дисципліна", value=selected["discipline"])
                topic = st.text_input("Тема", value=selected["topic"])
                description = st.text_area("Опис", value=selected["description"])
                activity_type = st.text_input(
                    "Тип навчальної діяльності", value=selected["activity_type"]
                )
                difficulty = st.slider(
                    "Рівень складності",
                    min_value=1,
                    max_value=5,
                    value=selected["difficulty"],
                )
                learning_goal = st.text_area(
                    "Навчальна мета", value=selected["learning_goal"]
                )
                submitted = st.form_submit_button("Зберегти зміни")
            if submitted:
                try:
                    save_educational_content(
                        engine,
                        {
                            "discipline": discipline,
                            "topic": topic,
                            "description": description,
                            "activity_type": activity_type,
                            "difficulty": difficulty,
                            "learning_goal": learning_goal,
                        },
                        selected["id"],
                    )
                    st.success("Зміни збережено.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))


def show_assessment() -> None:
    st.subheader("Аналіз відповідності")
    content = list_educational_content(engine)
    components = list_components(engine)
    if not content or not components:
        st.info("Додайте навчальні теми та ігрові компоненти перед оцінюванням.")
        return

    content_labels = {
        f'{item["discipline"]} — {item["topic"]}': item for item in content
    }
    selected_label = st.selectbox("Навчальна тема", list(content_labels))
    selected_content = content_labels[selected_label]
    st.caption(
        f'Мета: {selected_content["learning_goal"]} · '
        f'Тип діяльності: {selected_content["activity_type"]} · '
        f'Складність: {selected_content["difficulty"]}/5'
    )
    st.write("Оцініть кожен компонент за шкалою від 1 до 5.")

    with st.form("assessment_form"):
        all_scores = {}
        for component in components:
            with st.expander(f'{component["name"]} · {component["category"]}', expanded=False):
                st.caption(component["description"])
                component_ratings = []
                for index, (criterion, weight) in enumerate(CRITERIA):
                    rating = st.slider(
                        f"{criterion} (вага {weight:.0%})",
                        min_value=1,
                        max_value=5,
                        value=3,
                        key=f'component_{component["id"]}_criterion_{index}',
                    )
                    component_ratings.append(rating)
                all_scores[component["id"]] = component_ratings
        submitted = st.form_submit_button("Розрахувати рекомендації", type="primary")

    if submitted:
        try:
            assessment_id, results = save_assessment(
                engine, selected_content["id"], all_scores
            )
            results.sort(key=lambda result: result["weighted_score"], reverse=True)
            st.session_state["latest_assessment_id"] = assessment_id
            st.session_state["latest_results"] = results
        except (ValueError, SQLAlchemyError) as error:
            st.error(f"Не вдалося зберегти оцінювання: {error}")

    latest = st.session_state.get("latest_results")
    if latest:
        names = {item["id"]: item["name"] for item in components}
        st.markdown("#### Рекомендований рейтинг")
        st.dataframe(
            [
                {
                    "Місце": index,
                    "Ігровий компонент": names.get(item["component_id"], "Видалений компонент"),
                    "Оцінка": item["weighted_score"],
                    "Рівень відповідності": item["level"],
                }
                for index, item in enumerate(latest, start=1)
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.bar_chart(
            {
                names.get(item["component_id"], "Видалений компонент"): item["weighted_score"]
                for item in latest
            }
        )


def show_history() -> None:
    st.subheader("Рекомендації та історія оцінювань")
    records = list_assessments(engine)
    if not records:
        st.info("Збережених оцінювань поки немає.")
        return
    st.dataframe(
        [
            {
                "№": item["id"],
                "Дата": item["created_at"],
                "Дисципліна": item["discipline"],
                "Тема": item["topic"],
                "Середня оцінка": item["total_score"],
                "Рівень": item["level"],
            }
            for item in records
        ],
        use_container_width=True,
        hide_index=True,
    )
    labels = {
        f'#{item["id"]} · {item["discipline"]} — {item["topic"]} · {item["created_at"]}': item
        for item in records
    }
    selected = st.selectbox("Переглянути результати", list(labels))
    details = get_assessment_details(engine, labels[selected]["id"])
    if details:
        st.dataframe(
            [
                {
                    "Ігровий компонент": item["name"],
                    "Категорія": item["category"],
                    "Навчальна мета": item["goal_score"],
                    "Тип діяльності": item["activity_score"],
                    "Складність": item["difficulty_score"],
                    "Мотивація": item["motivation_score"],
                    "Практична доцільність": item["practicality_score"],
                    "Зважена оцінка": item["weighted_score"],
                    "Рівень": get_match_level(item["weighted_score"]),
                }
                for item in details
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.bar_chart(
            {item["name"]: item["weighted_score"] for item in details}
        )


with st.sidebar:
    st.markdown("## 🎮 GameEdu")
    st.caption("Платформа навчання з гейміфікацією")
    st.divider()
    page = st.radio(
        "Навігація",
        [
            "Головна",
            "Ігрові компоненти",
            "Освітній контент",
            "Аналіз відповідності",
            "Рекомендації та історія",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Empirical methods · Software Engineering")

page_descriptions = {
    "Головна": "Огляд бази знань та активності системи",
    "Ігрові компоненти": "Керуйте механіками та переглядайте їх за категоріями",
    "Освітній контент": "Організовуйте дисципліни й навчальні теми",
    "Аналіз відповідності": "Оцініть механіки та сформуйте персональний рейтинг",
    "Рекомендації та історія": "Переглядайте збережені оцінювання й порівнюйте результати",
}
st.markdown(
    f"""
    <div class="gameedu-hero">
        <h1>{page}</h1>
        <p>{page_descriptions[page]}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if page == "Головна":
    stats = get_statistics(engine)
    first, second, third = st.columns(3)
    first.metric("Ігрові компоненти", stats["components"])
    second.metric("Навчальні теми", stats["content"])
    third.metric("Оцінювання", stats["assessments"])
    st.markdown("### Почніть роботу")
    start_col, info_col = st.columns([1.2, 1])
    with start_col:
        st.info(
            "Оберіть навчальну тему, оцініть ігрові компоненти за п'ятьма критеріями "
            "та отримайте рейтинг рекомендацій."
        )
    with info_col:
        st.markdown(
            """
            **Метод оцінювання**

            Навчальна мета — 30% · Тип діяльності — 25%  
            Складність — 15% · Мотивація — 15%  
            Практична доцільність — 15%
            """
        )
elif page == "Ігрові компоненти":
    show_component_management()
elif page == "Освітній контент":
    show_education_management()
elif page == "Аналіз відповідності":
    show_assessment()
else:
    show_history()
