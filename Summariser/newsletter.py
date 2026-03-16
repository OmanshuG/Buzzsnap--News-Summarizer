import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from auth import db
from news import fetch_top_news, extract_article_fallback
from newspaper import Article, Config
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
sender_email = os.getenv("SENDER_EMAIL")
sender_password = os.getenv("SENDER_PASSWORD")

def generate_trending_news_summaries(count=5):
    items = fetch_top_news()[:count]
    summaries = []
    for item in items:
        title = item.title.text
        link = item.link.text
        try:
            config = Config()
            config.browser_user_agent = 'Mozilla/5.0'
            article = Article(link, config=config)
            article.download()
            article.parse()
            article.nlp()
            summary = article.summary.strip()
        except:
            summary = extract_article_fallback(link) or "No summary available."
        summaries.append({'title': title, 'link': link, 'summary': summary})
    return summaries

def send_newsletter(subject, content, recipient_email, sender_email, sender_password):
    try:
        message = MIMEMultipart()
        message['From'] = sender_email
        message['To'] = recipient_email
        message['Subject'] = subject
        message.attach(MIMEText(content, 'html'))

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender_email, sender_password)
            server.send_message(message)
        print(f"✅ Email sent successfully to {recipient_email}")
    except Exception as e:
        print(f"❌ Failed to send email to {recipient_email}: {e}")

def send_newsletter_to_all_users(sender_email, sender_password):
    users = db['users'].find({"subscribed": True})  # Only subscribed users
    summaries = generate_trending_news_summaries()

    html_content = "<h2>📰 Trending News Summary from BuzzSnap</h2><ul>"
    for news in summaries:
        html_content += f"<li><strong>{news['title']}</strong><br><a href='{news['link']}'>Read More</a><br>{news['summary']}</li><br>"
    html_content += "</ul>"

    for user in users:
        email = user.get("email")
        if email:
            send_newsletter(
                subject="🗞️ Your BuzzSnap Trending News Digest",
                content=html_content,
                recipient_email=email,
                sender_email=sender_email,
                sender_password=sender_password
            )


# Uncomment the line below to manually test the newsletter sending
# send_newsletter_to_all_users()
