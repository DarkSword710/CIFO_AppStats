import glob
import pandas as pd
import streamlit as st
import plotly.express as px

#Funció per convertir un valor decimal (0 a 5) en estrelles visuals
def format_stars(rating):
    if pd.isna(rating):
        return "Sense valoració"
    
    #Arrodonim o calculem estrelles plenes i buides
    full_stars = int(rating)
    half_star = 0
    if full_stars != rating:
        half_star = 1
    empty_stars = 5 - full_stars - half_star
    
    #Generem els caràcters d'estrelles
    return("★" * full_stars + "⯪" * half_star + "☆" * empty_stars)

#Funció per evitar arrodonir NaNs    
def round_if_not_na(value, decimals):
    if pd.isna(value):
        return value
    return value.round(decimals)

#Funció que elimina el check de totes les checkboxes excepte la marcada
def on_change_checkbox(current_key):

    for key in checkbox_keys:
        if key != current_key:
            st.session_state[key] = False

#LLEGIR EL DATASET-------------------------------------------------------------------------------------------------------------
df = pd.read_csv('./dat/apps.xz')

#Crear columnes amb la mitjana de puntuació i preu d'ambdues botigues
df['Rating_Avg'] = df[['Rating_Google', 'Rating_Apple']].mean(axis=1).round(1)
df['Price_Avg'] = df[['Price_Google', 'Price_Apple']].mean(axis=1).round(2)

#Crea una columna amb noms a utilitzar pels gráfics
df['Display_Name'] = df['Name_Google'].fillna(df['Name_Apple'])
df['Display_Dev'] = df['Dev_Google'].fillna(df['Dev_Apple'])

#Interfície a Streamlit--------------------------------------------------------------------------------------------------------

#Configuració per ampliar els marges
st.set_page_config(
    page_title="App Stats: Data comparison",
    layout="wide"
)

#Sidebar: Camps utilitzats per filtrar el dataset------------------------------------------------------------------------------
st.sidebar.title("Filters:")

name = st.sidebar.text_input("Name:",
                             help="Searches apps whose names contain what is typed in this field. " \
                                "Both Google Play Store and Apple App Store names are taken into account.",
                             placeholder="Example: WhatsApp")

dev = st.sidebar.text_input("Developer:",
                            help="Searches apps whose developer's name contain what is typed in this field. " \
                                "Both Google Play Store and Apple App Store developer's names are taken into account.",
                            placeholder="Example: Meta")

category = st.sidebar.multiselect("Category:",
                                  df['Category'].drop_duplicates().dropna().sort_values(),
                                  help="Searches apps by the categories they are flagged as. " \
                                    "Some categories are grouped for consistency between Google Play Store and Apple App Store.",
                                  placeholder="Select a category")

age_rating = st.sidebar.multiselect("Age Rating:",
                                    df['Age_Rating'].drop_duplicates().dropna().sort_values(),
                                    help="Searches apps by their age rating. " \
                                        "Age ratings have been standarized between Google Play Store and Apple App Store.",
                                    placeholder="Select an age rating")

price = st.sidebar.slider("Price",
                          pd.concat([df['Price_Google'],
                                     df['Price_Apple']]).min(),
                          pd.concat([df['Price_Google'],
                                     df['Price_Apple']]).max(),
                          (pd.concat([df['Price_Google'],
                                      df['Price_Apple']]).min(),
                           pd.concat([df['Price_Google'],
                                      df['Price_Apple']]).max()),
                           help="Searches apps by price within the selected range. " \
                            "Both Google Play Store and Apple App Store prices are taken into account.")

rating = st.sidebar.slider("Rating",
                           pd.concat([df['Rating_Google'],
                                      df['Rating_Apple']]).min(),
                           pd.concat([df['Rating_Google'],
                                      df['Rating_Apple']]).max(),
                           (pd.concat([df['Rating_Google'],
                                       df['Rating_Apple']]).min(),
                            pd.concat([df['Rating_Google'],df['Rating_Apple']]).max()),
                            help="Searches apps by rating within the selected range. " \
                                "Both Google Play Store and Apple App Store ratings are taken into account.")

checkbox_keys = []

key = 'google_only'
st.sidebar.checkbox('Google only',
                    key=key,
                    help="Searches apps that are available exclusively in the Google Play Store. " \
                        'Selecting this option deselects the checkboxes "Apple only" and "Available in both".',
                    on_change=on_change_checkbox,
                    args=(key,))
checkbox_keys.append(key)

key = 'apple_only'
st.sidebar.checkbox('Apple only',
                    key=key,
                    help="Searches apps that are available exclusively in the Apple App Store. " \
                        'Selecting this option deselects the checkboxes "Google only" and "Available in both".',
                    on_change=on_change_checkbox,
                    args=(key,))
checkbox_keys.append(key)

key = 'both'
st.sidebar.checkbox('Available in both',
                    key=key,
                    help="Searches apps that are available in both the Apple App Store and Google Play Store simultaneously. " \
                        'Selecting this option deselects the checkboxes "Google only" and "Apple only".',
                    on_change=on_change_checkbox,
                    args=(key,))
checkbox_keys.append(key)

#Filtrat del dataset-------------------------------------------------------------------------------------------------------------
df_filter = df

if name != "":
    df_filter = df_filter[df_filter['Name_Google'].str.contains(name, case=False) |
                          df_filter['Name_Apple'].str.contains(name, case=False)]

if dev != "":
    df_filter = df_filter[df_filter['Dev_Google'].str.contains(dev, case=False) |
                          df_filter['Dev_Apple'].str.contains(dev, case=False)]

if len(category) > 0:
    df_filter = df_filter[df_filter['Category'].isin(category)]

if len(age_rating) > 0:
    df_filter = df_filter[df_filter['Age_Rating'].isin(age_rating)]

df_filter = df_filter[df_filter['Price_Google'].between(price[0],
                                                        price[1]) |
                      df_filter['Price_Apple'].between(price[0],
                                                       price[1])]

df_filter = df_filter[df_filter['Rating_Google'].between(rating[0],
                                                         rating[1]) |
                      df_filter['Rating_Apple'].between(rating[0],
                                                        rating[1]) |
                      df_filter['Rating_Avg'].between(rating[0],
                                                      rating[1])]

if st.session_state['google_only']:
    df_filter = df_filter[df_filter['In_Google'] &
                          ~df_filter['In_Apple']]
    
elif st.session_state['apple_only']:
    df_filter = df_filter[~df_filter['In_Google'] &
                          df_filter['In_Apple']]

elif st.session_state['both']:
    df_filter = df_filter[df_filter['In_Google'] &
                          df_filter['In_Apple']]

#MAIN BODY: Gráfics i métriques---------------------------------------------------------------------------------------------
st.title("📱App Stats: Data comparison📱", text_alignment="center")
st.divider(width="stretch")
#Métriques------------------------------------------------------------------------------------------------------------------
#Mostrar métriques per columnes---------------------------------------------------------------------------------------------
col_g, col_t, col_a = st.columns([0.3, 0.4, 0.3])

#Títols de les columnes-----------------------------------------------------------------------------------------------------
col_g.markdown(f"### Google Play",
            text_alignment="center")

col_a.markdown(f"### App Store",
            text_alignment="center")

#Ratings mitjans-------------------------------------------------------------------------------------------------------------
rating_avg_g = round_if_not_na(df_filter['Rating_Google'].mean(), 1)
rating_avg_a = round_if_not_na(df_filter['Rating_Apple'].mean(), 1)
rating_avg_t = round_if_not_na(df_filter['Rating_Avg'].mean(), 1)

rating_arrow_g = "off"
rating_arrow_a = "off"

rating_color_g = "off"
rating_color_a = "off"

#Mostra el rating numéric com a delta i el marca en comparació amb l'altra botiga. L'if neteja els NaNs
if rating_avg_g > rating_avg_a:
    rating_arrow_g = "up"
    rating_color_g = "normal"

    rating_arrow_a = "down"
    rating_color_a = "inverse"

elif rating_avg_g < rating_avg_a:
    rating_arrow_g = "down"
    rating_color_g = "inverse"

    rating_arrow_a = "up"
    rating_color_a = "normal"

col_g.metric(label="Google Play average rating",
            value=format_stars(rating_avg_g),
            delta=rating_avg_g,
            delta_color=rating_color_g,
            icon="⭐",
            border=True,
            delta_arrow=rating_arrow_g)

col_t.metric(label="Total average rating",
            value=format_stars(rating_avg_t),
            delta=rating_avg_t,
            delta_color="off",
            icon="⭐",
            border=True,
            delta_arrow="off")

col_a.metric(label="Apple App Store average rating",
            value=format_stars(rating_avg_a),
            delta=rating_avg_a,
            delta_color=rating_color_a,
            icon="⭐",
            border=True,
            delta_arrow=rating_arrow_a)

#Preus mitjans----------------------------------------------------------------------------------------------------------------
price_avg_g = round_if_not_na(df_filter['Price_Google'].mean(), 2)
price_avg_a = round_if_not_na(df_filter['Price_Apple'].mean(), 2)
price_avg_t = round_if_not_na(df_filter['Price_Avg'].mean(), 2)

price_delta_g = 0.00
price_delta_a = 0.00

#Mostra el delta respecte a la mitjana total si els valors no son NaN
if not pd.isna(price_avg_g):
    price_delta_g = round_if_not_na(price_avg_g - price_avg_t, 2)

if not pd.isna(price_avg_a):
    price_delta_a = round_if_not_na(price_avg_a - price_avg_t, 2)

col_g.metric(label="Google Play average price",
            value=price_avg_g,
            delta=price_delta_g,
            delta_color="inverse",
            icon="💵",
            border=True,
            format="dollar")

col_t.metric(label="Total average price",
            value=price_avg_t,
            icon="💵",
            border=True,
            format="dollar")

col_a.metric(label="Apple App Store average price",
            value=price_avg_a,
            delta=price_delta_a,
            delta_color="inverse",
            icon="💵",
            border=True,
            format="dollar")
#Pestanyes-------------------------------------------------------------------------------------------------------------------------
tab_graph, tab_csv, tab_about = st.tabs(["Graphics", "Dataframe", "About"])
#Gràfics---------------------------------------------------------------------------------------------------------------------------
with tab_graph:
    #Top 10 Apps per rating--------------------------------------------------------------------------------------------------------
    fig_top_rating = px.bar(df_filter
                            .sort_values(by='Rating_Avg',
                                         ascending=False)
                            .head(10),
                            x='Display_Name',
                            y='Rating_Avg',
                            color='Rating_Avg',
                            labels={'Display_Name':'App',
                                    'Rating_Avg':'Rating Average'},
                            title='Top 10 rated apps',
                            subtitle='On average of both stores',
                            color_continuous_scale=px.colors.sequential.thermal)

    #Elimina la llegenda de colors
    fig_top_rating.update(layout_coloraxis_showscale=False)

    #Top 10 desenvolupadors per rating----------------------------------------------------------------------------------------------
    fig_dev_rating = px.bar(df_filter
                            .groupby('Display_Dev')
                            ['Rating_Avg']
                            .mean()
                            .sort_values(ascending=False)
                            .reset_index()
                            .head(10),
                            x='Display_Dev',
                            y='Rating_Avg',
                            color='Rating_Avg',
                            labels={'Display_Dev':'Developer',
                                    'Rating_Avg':'Rating Average'},
                            title='Top 10 rated developers',
                            subtitle='On average of both stores',
                            color_continuous_scale=px.colors.sequential.thermal)

    #Elimina la llegenda de colors
    fig_dev_rating.update(layout_coloraxis_showscale=False)

    #Percentatge d'apps per categoria-----------------------------------------------------------------------------------------------
    fig_categories = px.pie(df_filter
                            ['Category']
                            .value_counts()
                            .reset_index(),
                            names='Category',
                            values='count',
                            color='Category',
                            labels={'Category':'Category',
                                    'count':'Amount'},
                            title='Apps by category',
                            color_discrete_sequence=px.colors.qualitative.Plotly,
                            hole= 0.3)

    #Percentatge d'apps per clasificació d'edat-------------------------------------------------------------------------------------
    fig_age_ratings = px.pie(df_filter['Age_Rating']
                             .value_counts()
                             .reset_index(),
                             names='Age_Rating',
                             values='count',
                             color='Age_Rating',
                             labels={'Age_Rating':'Age_Rating',
                                     'count':'Amount'},
                             title='Apps by age rating',
                             color_discrete_sequence=px.colors.qualitative.Plotly,
                             hole= 0.3)

    #Mitjana de rating per categoria------------------------------------------------------------------------------------------------
    fig_category_rating = px.bar(df_filter
                                 .groupby('Category')
                                 ['Rating_Avg']
                                 .mean()
                                 .sort_values(ascending=False)
                                 .reset_index(),
                                 x='Category',
                                 y='Rating_Avg',
                                 color='Rating_Avg',
                                 labels={'Category':'Category',
                                         'Rating_Avg':'Rating Average'},
                                 title='App rating by category',
                                 subtitle='On average of both stores',
                                 color_continuous_scale=px.colors.sequential.thermal)

    #Elimina la llegenda de colors
    fig_category_rating.update(layout_coloraxis_showscale=False)

    #Mitjana de preu per categoria--------------------------------------------------------------------------------------------------
    fig_category_price = px.bar(df_filter
                                .groupby('Category')
                                ['Price_Avg']
                                .mean()
                                .sort_values()
                                .reset_index(),
                                x='Category',
                                y='Price_Avg',
                                color='Price_Avg',
                                labels={'Category':'Category',
                                        'Price_Avg':'Price Average'},
                                title='App price by category',
                                subtitle='On average of both stores',
                                color_continuous_scale=px.colors.sequential.Emrld)

    #Elimina la llegenda de colors
    fig_category_price.update(layout_coloraxis_showscale=False)

    #Mostrar gràfics per columnes---------------------------------------------------------------------------------------------------
    col_l, col_r = st.columns([0.5, 0.5])

    col_l.plotly_chart(fig_top_rating)
    col_r.plotly_chart(fig_dev_rating)
    col_l.plotly_chart(fig_categories)
    col_r.plotly_chart(fig_age_ratings)
    col_l.plotly_chart(fig_category_rating)
    col_r.plotly_chart(fig_category_price)

#Mostrar taula filtrada-------------------------------------------------------------------------------------------------------------
with tab_csv:
    st.subheader("Apps in filter:")
    st.dataframe(df_filter, width='stretch')

#Mostrar informació adicional
with tab_about:
    st.text("Dataset compiled from the following sources:")
    st.page_link("https://www.kaggle.com/datasets/gauthamp10/google-playstore-apps/data",
                 label="Kaggle - Google Play Store Apps - by Gautham Prakash & Jithin Koshy",
                 icon="🔗")
    st.page_link("https://www.kaggle.com/datasets/gauthamp10/apple-appstore-apps",
                 label="Kaggle - Apple AppStore Apps - by Gautham Prakash",
                 icon="🔗")
    st.text("Dataset filtered so that Google Play Store apps have at least 5k downloads and Apple App Store apps have 10 reviews.")
    st.divider()
    st.text("Created by Adrià Ortiz Martinez - December 2026")
    st.page_link("https://github.com/DarkSword710",
                 label="GitHub",
                 icon="🔗")
    st.page_link("https://www.linkedin.com/in/adri%C3%A0-ortiz-martinez-1502831b6/",
                 label="LinkedIn",
                 icon="🔗")
