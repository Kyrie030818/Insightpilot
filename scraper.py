import requests
import time
import urllib.parse
from datetime import datetime

def fetch_reddit_reviews(keyword: str, limit: int = 50) -> str:
    """
    通过 PullPush API 搜索关键词，并抓取 Reddit 真实的评论数据。
    （替代原生的 search.json，解决国内/云服务器 No route to host 屏蔽问题）
    """
    if not keyword.strip():
        return "错误：请输入搜索关键词。"
    
    headers = {
        'User-Agent': 'InsightPilot-DataScraper/1.0'
    }
    
    encoded_keyword = urllib.parse.quote(keyword)
    # 使用 PullPush 开放接口，不受 Reddit 官方屏蔽限制
    search_url = f"https://api.pullpush.io/reddit/search/comment/?q={encoded_keyword}&size={limit}"
    
    try:
        res = requests.get(search_url, headers=headers, timeout=15)
        if res.status_code != 200:
            return f"搜索 Reddit 评论失败，状态码: {res.status_code}。请稍后重试。"
            
        data = res.json()
        comments = data.get('data', [])
        
        if not comments:
            return f"未找到关于 '{keyword}' 的 Reddit 讨论评论。"
            
        reviews = []
        
        for c in comments:
            body = c.get('body', '')
            if body and body not in ['[deleted]', '[removed]']:
                score = c.get('score', 0)
                created_utc = c.get('created_utc', 0)
                subreddit = c.get('subreddit', 'unknown')
                
                # 转换时间
                try:
                    date_str = datetime.fromtimestamp(created_utc).strftime('%Y-%m-%d %H:%M')
                except:
                    date_str = "未知时间"
                
                reviews.append(f"【来源: r/{subreddit} | 时间: {date_str} | 赞: {score}】 {body}")
                
        if not reviews:
            return "未找到任何有效评论。"
            
        return "\n".join(reviews)
        
    except Exception as e:
        return f"抓取 Reddit 发生异常: {str(e)}"

def fetch_google_play_reviews(keyword: str, limit: int = 50) -> str:
    """
    通过 google-play-scraper 库真实抓取 Google Play 商店评价。
    由于 search 方法有时会返回 None 的 appId，如果输入的是包名格式，则直接使用；
    否则使用 search 搜索，若失败则提示用户输入包名。
    """
    if not keyword.strip():
        return "错误：请输入 App 包名或名称。"
        
    try:
        from google_play_scraper import search, reviews, Sort
        
        app_id = keyword.strip()
        app_title = keyword.strip()
        
        # 1. 判断是否已经是包名格式 (包含 '.')，如果不是，尝试搜索
        if '.' not in app_id:
            # 修改 lang 为 zh，以便更好地匹配中文 App 名称搜索
            search_results = search(keyword, lang='zh', country='us', n_hits=1)
            if not search_results or search_results[0].get('appId') is None:
                # 某些情况下，库的解析规则失效会导致 appId 为 None
                return f"无法自动通过名称 '{keyword}' 找到应用包名。请直接输入应用的 Package Name (例如: com.tencent.mm, com.whatsapp)"
                
            app_id = search_results[0]['appId']
            app_title = search_results[0]['title']
        
        # 2. 抓取评论
        result, _ = reviews(
            app_id,
            lang='zh', # 抓取中文评价，如果有的话
            country='us',
            sort=Sort.NEWEST,
            count=limit
        )
        
        if not result:
            return f"成功找到应用 '{app_title}' ({app_id})，但未获取到评论数据。"
            
        parsed_reviews = []
        for r in result:
            score = r.get('score', 5)
            content = r.get('content', '')
            date = r.get('at')
            date_str = date.strftime('%Y-%m-%d %H:%M') if date else '未知时间'
            
            parsed_reviews.append(f"【App: {app_title} | 时间: {date_str} | 评分: {score}星】 {content}")
            
        return "\n".join(parsed_reviews)
        
    except ImportError:
        return "错误：缺少依赖库。请在终端运行: pip install google-play-scraper"
    except Exception as e:
        return f"抓取 Google Play 时发生错误: {str(e)}"

def fetch_app_store_reviews(keyword: str, limit: int = 50, sort_by: str = "helpful") -> str:
    """
    通过 Apple 官方接口搜索关键词获取 App ID，再通过 RSS API 抓取 App Store 真实评论。
    """
    if not keyword.strip():
        return "错误：请输入 App 名称。"
        
    encoded_keyword = urllib.parse.quote(keyword)
    # 添加 &country=cn 支持中文 App 的精确搜索
    search_url = f"https://itunes.apple.com/search?term={encoded_keyword}&entity=software&limit=1&country=cn"
    
    try:
        # 1. 搜索获取 App ID
        search_res = requests.get(search_url, timeout=10)
        search_data = search_res.json()
        
        if search_data.get('resultCount', 0) == 0:
            return f"未在 App Store 找到名为 '{keyword}' 的应用，请尝试其他关键词。"
            
        app_id = str(search_data['results'][0]['trackId'])
        app_title = search_data['results'][0]['trackName']
        
        # 2. 抓取评论
        api_sort = "mostHelpful" if sort_by == "helpful" else "mostRecent"
        
        url1 = f"https://itunes.apple.com/cn/rss/customerreviews/page=1/id={app_id}/sortBy={api_sort}/json"
        url2 = f"https://itunes.apple.com/cn/rss/customerreviews/page=2/id={app_id}/sortBy={api_sort}/json"
        url3 = f"https://itunes.apple.com/cn/rss/customerreviews/page=3/id={app_id}/sortBy={api_sort}/json"
        
        entries = []
        for url in [url1, url2, url3]:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                entries.extend(data.get("feed", {}).get("entry", []))
        
        if not entries:
            return f"成功找到应用 '{app_title}' ({app_id})，但该应用最近没有评论数据。"
            
        parsed_reviews = []
        for entry in entries:
            if "author" not in entry:
                continue
                
            title = entry.get("title", {}).get("label", "")
            content = entry.get("content", {}).get("label", "")
            rating_str = entry.get("im:rating", {}).get("label", "5")
            updated_str = entry.get("updated", {}).get("label", "")
            
            if updated_str and "T" in updated_str:
                date_part = updated_str.split("T")[0]
                time_part = updated_str.split("T")[1][:5]
                formatted_date = f"{date_part} {time_part}"
            else:
                formatted_date = "未知时间"
                
            try:
                rating = int(rating_str)
            except ValueError:
                rating = 5
                
            parsed_reviews.append({
                "rating": rating,
                "title": title,
                "content": content,
                "date": formatted_date
            })
            
        if sort_by == "lowest":
            parsed_reviews.sort(key=lambda x: x["rating"])
        elif sort_by == "highest":
            parsed_reviews.sort(key=lambda x: x["rating"], reverse=True)
        
        target_reviews = parsed_reviews[:limit]
        
        reviews = []
        for r in target_reviews:
            reviews.append(f"【App: {app_title} | {r['date']} | 评分: {r['rating']}星】 标题: {r['title']} | 内容: {r['content']}")
            
        return "\n".join(reviews)
        
    except requests.exceptions.RequestException as e:
        return f"网络请求失败，无法抓取数据: {str(e)}"
    except Exception as e:
        return f"解析数据时发生错误: {str(e)}"
