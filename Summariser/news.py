import streamlit as st
from PIL import Image
from bs4 import BeautifulSoup as soup
from urllib.request import urlopen
import io
import nltk
import requests
from newspaper import Article, Config
import trafilatura
import logging
from auth import add_bookmark, remove_bookmark


nltk.download('punkt')

logging.basicConfig(level=logging.INFO)

# Fetch news by topic
def fetch_news_search_topic(topic):
    site = f'https://news.google.com/rss/search?q={topic}'
    rd = urlopen(site).read()
    sp_page = soup(rd, 'xml')
    return sp_page.find_all('item')

# Fetch top news
def fetch_top_news():
    site = 'https://news.google.com/news/rss'
    rd = urlopen(site).read()
    sp_page = soup(rd, 'xml')
    return sp_page.find_all('item')

# Fetch category-specific news
def fetch_category_news(topic):
    site = f'https://news.google.com/news/rss/headlines/section/topic/{topic}'
    rd = urlopen(site).read()
    sp_page = soup(rd, 'xml')
    return sp_page.find_all('item')

# Extract article text
def extract_article_fallback(url):
    downloaded = trafilatura.fetch_url(url)
    if downloaded:
        return trafilatura.extract(downloaded)
    return None

# Fetch article poster image
def fetch_news_poster(poster_link):
    try:
        u = requests.get(poster_link)
        image = Image.open(io.BytesIO(u.content))
        st.image(image, use_column_width=True)
    except Exception as e:
        st.image('./Meta/no_image.jpg', use_column_width=True)

# Fetch image from Google
def fetch_image_from_google(query):
    api_key = 'AIzaSyDlyK7HLw9_-5Bq9UK4bMLT2XawhtbuLjQ'  # API Key from Google Cloud
    cse_id = '15bc5ac06f7c94331'  # Custom Search Engine ID
    search_url = f"https://www.googleapis.com/customsearch/v1?q={query}&searchType=image&key={api_key}&cx={cse_id}&num=1"

    try:
        response = requests.get(search_url)
        data = response.json()
        if 'items' in data:
            return data['items'][0]['link']
        else:
            return None
    except Exception as e:
        logging.error(f"Error fetching image from Google CSE: {e}")
        return None

# Display news on the frontend
def display_news(list_of_news, news_quantity, is_bookmarked=False):
    c = 0
    for news in list_of_news:
        c += 1
        title = news['title'] if is_bookmarked else news.title.text
        link = news['link'] if is_bookmarked else news.link.text
        pub_date = news['pubDate'] if is_bookmarked else news.pubDate.text
        source = news.get('source', 'Unknown') if is_bookmarked else news.source.text

        st.write(f'**({c}) {title}**')

        if is_bookmarked:
            image_url = news.get('image_url', None)
            if image_url:
                st.image(image_url, caption="Related Image", use_column_width=True)
            else:
                fetch_news_poster(link)
        else:
            image_url = fetch_image_from_google(title)
            if image_url:
                st.image(image_url, caption="Related Image", use_column_width=True)
            else:
                st.image('./Meta/no_image.jpg', use_column_width=True)

        try:
            config = Config()
            config.browser_user_agent = 'Mozilla/5.0'
            article = Article(link, config=config)
            article.download()
            article.parse()
            article.nlp()
            summary = article.summary.strip()
            if not summary:
                raise Exception("Empty summary")
        except Exception as e:
            summary = extract_article_fallback(link)
            if not summary:
                summary = "⚠️ Unable to summarize this article."

        with st.expander(title):
            st.markdown(f"<div style='text-align: justify; font-size: 20px;'>{summary}</div>", unsafe_allow_html=True)
            st.success(f"Published Date: {pub_date}")

        if not is_bookmarked:
            st.markdown(f"[Read full article]({link})")

            # Bookmark button for each article
            if st.button(f"Bookmark Article {c}"):
                bookmark_data = {
                    "title": title,
                    "link": link,
                    "summary": summary
                }
                success, msg = add_bookmark(st.session_state['username'], bookmark_data)
                if success:
                    st.success(f"Bookmarked: {title}")
                else:
                    st.error(msg)

        if c >= news_quantity:
            break

# Show bookmarks panel
def show_bookmarks():
    if 'bookmarked_articles' in st.session_state and st.session_state.bookmarked_articles:
        st.subheader("💙 Bookmarked Articles")
        for idx, article in enumerate(st.session_state.bookmarked_articles, 1):
            st.write(f"**{idx}. {article['title']}**")
            st.write(f"[Read more]({article['link']})")
            st.write(f"Summary: {article['summary']}")
            st.write("---")
    else:
        st.write("You have no bookmarks yet!")

# Main run function to display content
def run():
    st.title("BuzzSnap: A Summarised News📰")
    image = Image.open('./Meta/logo.png')

    col1, col2, col3 = st.columns([5, 6, 6])
    with col2:
        st.image(image, use_column_width=True)

    if 'selected_category' not in st.session_state:
        st.session_state.selected_category = None
    if 'selected_topic' not in st.session_state:
        st.session_state.selected_topic = None
    if 'searched_topic' not in st.session_state:
        st.session_state.searched_topic = ''
    if 'news_list' not in st.session_state:
        st.session_state.news_list = []
    if 'news_count' not in st.session_state:
        st.session_state.news_count = 5

    if st.button("🔄 Refresh News"):
        if st.session_state.selected_category == 'Trending🔥 News':
            st.session_state.news_list = fetch_top_news()
        elif st.session_state.selected_category == 'Favourite💙 Topics' and st.session_state.selected_topic:
            st.session_state.news_list = fetch_category_news(st.session_state.selected_topic)
        elif st.session_state.selected_category == 'Search🔍 Topic' and st.session_state.searched_topic:
            st.session_state.news_list = fetch_news_search_topic(st.session_state.searched_topic)

    category = ['--Select--', 'Trending🔥 News', 'Favourite💙 Topics', 'Search🔍 Topic']
    cat_op = st.selectbox('Select your Category', category, index=category.index(
        st.session_state.selected_category) if st.session_state.selected_category else 0)

    if cat_op == '--Select--':
        st.warning('Please select Type!!')

    elif cat_op == 'Trending🔥 News':
        st.session_state.selected_category = cat_op
        st.session_state.news_count = st.slider('Number of News:', 5, 25, st.session_state.news_count)
        if not st.session_state.news_list:
            st.session_state.news_list = fetch_top_news()
        st.subheader("✅ Here is the Trending🔥 news for you")
        display_news(st.session_state.news_list, st.session_state.news_count)

    elif cat_op == 'Favourite💙 Topics':
        st.session_state.selected_category = cat_op
        av_topics = ['Choose Topic', 'WORLD', 'NATION', 'BUSINESS', 'TECHNOLOGY', 'ENTERTAINMENT', 'SPORTS', 'SCIENCE',
                     'HEALTH']
        chosen_topic = st.selectbox("Choose your favourite Topic", av_topics, index=av_topics.index(
            st.session_state.selected_topic) if st.session_state.selected_topic else 0)
        if chosen_topic != 'Choose Topic':
            st.session_state.selected_topic = chosen_topic
            st.session_state.news_count = st.slider('Number of News:', 5, 25, st.session_state.news_count)
            if not st.session_state.news_list:
                st.session_state.news_list = fetch_category_news(chosen_topic)
            st.subheader(f"✅ Here are some {chosen_topic} News for you")
            display_news(st.session_state.news_list, st.session_state.news_count)
        else:
            st.warning("Please Choose the Topic")

    elif cat_op == 'Search🔍 Topic':
        st.session_state.selected_category = cat_op
        user_topic = st.text_input("Enter your Topic🔍", value=st.session_state.searched_topic)
        st.session_state.news_count = st.slider('Number of News:', 5, 15, st.session_state.news_count)
        if st.button("Search") and user_topic:
            st.session_state.searched_topic = user_topic.replace(' ', '')
            st.session_state.news_list = fetch_news_search_topic(st.session_state.searched_topic)
        if st.session_state.news_list:
            st.subheader(f"✅ Here are some {st.session_state.searched_topic.capitalize()} News for you")
            display_news(st.session_state.news_list, st.session_state.news_count)
