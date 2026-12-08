import asyncio
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright

from conf import BASE_DIR, LOCAL_CHROME_PATH
from uploader.douyin_uploader.main import DouYinVideo
from uploader.ks_uploader.main import KSVideo
from uploader.tencent_uploader.main import TencentVideo
from uploader.wechat_uploader.article import WechatArticle
from uploader.xiaohongshu_uploader.main import XiaoHongShuVideo
from utils.base_social_media import set_init_script
from utils.constant import TencentZoneTypes
from utils.files_times import generate_schedule_time_next_day


def post_video_tencent(title,files,tags,account_file,category=TencentZoneTypes.LIFESTYLE.value,enableTimer=False,videos_per_day = 1, daily_times=None,start_days = 0, is_draft=False):
    # 生成文件的完整路径
    account_file = [Path(BASE_DIR / "cookiesFile" / file) for file in account_file]
    files = [Path(BASE_DIR / "videoFile" / file) for file in files]
    if enableTimer:
        publish_datetimes = generate_schedule_time_next_day(len(files), videos_per_day, daily_times,start_days)
    else:
        publish_datetimes = [0 for i in range(len(files))]
    for index, file in enumerate(files):
        for cookie in account_file:
            print(f"文件路径{str(file)}")
            # 打印视频文件名、标题和 hashtag
            print(f"视频文件名：{file}")
            print(f"标题：{title}")
            print(f"Hashtag：{tags}")
            app = TencentVideo(title, str(file), tags, publish_datetimes[index], cookie, category, is_draft)
            asyncio.run(app.main(), debug=False)


def post_video_DouYin(title,files,tags,account_file,category=TencentZoneTypes.LIFESTYLE.value,enableTimer=False,videos_per_day = 1, daily_times=None,start_days = 0,
                      thumbnail_path = '',
                      productLink = '', productTitle = ''):
    # 生成文件的完整路径
    account_file = [Path(BASE_DIR / "cookiesFile" / file) for file in account_file]
    files = [Path(BASE_DIR / "videoFile" / file) for file in files]
    if enableTimer:
        publish_datetimes = generate_schedule_time_next_day(len(files), videos_per_day, daily_times,start_days)
    else:
        publish_datetimes = [0 for i in range(len(files))]
    for index, file in enumerate(files):
        for cookie in account_file:
            print(f"文件路径{str(file)}")
            # 打印视频文件名、标题和 hashtag
            print(f"视频文件名：{file}")
            print(f"标题：{title}")
            print(f"Hashtag：{tags}")
            app = DouYinVideo(title, str(file), tags, publish_datetimes[index], cookie, thumbnail_path, productLink, productTitle)
            asyncio.run(app.douyin_upload_video(), debug=False)


def post_video_ks(title,files,tags,account_file,category=TencentZoneTypes.LIFESTYLE.value,enableTimer=False,videos_per_day = 1, daily_times=None,start_days = 0):
    # 生成文件的完整路径
    account_file = [Path(BASE_DIR / "cookiesFile" / file) for file in account_file]
    files = [Path(BASE_DIR / "videoFile" / file) for file in files]
    if enableTimer:
        publish_datetimes = generate_schedule_time_next_day(len(files), videos_per_day, daily_times,start_days)
    else:
        publish_datetimes = [0 for i in range(len(files))]
    for index, file in enumerate(files):
        for cookie in account_file:
            print(f"文件路径{str(file)}")
            # 打印视频文件名、标题和 hashtag
            print(f"视频文件名：{file}")
            print(f"标题：{title}")
            print(f"Hashtag：{tags}")
            app = KSVideo(title, str(file), tags, publish_datetimes[index], cookie)
            asyncio.run(app.main(), debug=False)

def post_video_xhs(title,files,tags,account_file,category=TencentZoneTypes.LIFESTYLE.value,enableTimer=False,videos_per_day = 1, daily_times=None,start_days = 0):
    # 生成文件的完整路径
    account_file = [Path(BASE_DIR / "cookiesFile" / file) for file in account_file]
    files = [Path(BASE_DIR / "videoFile" / file) for file in files]
    file_num = len(files)
    if enableTimer:
        publish_datetimes = generate_schedule_time_next_day(file_num, videos_per_day, daily_times,start_days)
    else:
        publish_datetimes = 0
    for index, file in enumerate(files):
        for cookie in account_file:
            # 打印视频文件名、标题和 hashtag
            print(f"视频文件名：{file}")
            print(f"标题：{title}")
            print(f"Hashtag：{tags}")
            app = XiaoHongShuVideo(title, file, tags, publish_datetimes, cookie)
            asyncio.run(app.main(), debug=False)


def post_article_wechat(title, content, files, account_file, category=0, is_draft=False, digest=""):
    account_files = [Path(BASE_DIR / "cookiesFile" / f) for f in account_file]
    cover_path = None
    for f in (files or []):
        p = Path(BASE_DIR / "videoFile" / f)
        if p.exists() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            cover_path = p
            break

    body_text = (content or "").strip() or title
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as tmp:
        tmp.write(body_text)
        tmp_path = Path(tmp.name)

    try:
        for cookie in account_files:
            app = WechatArticle(
                title=title[:64],
                content_file=tmp_path,
                account_file=cookie,
                digest=(digest or "")[:120] or None,
                cover=cover_path,
                originality="original" if category == 1 else "none",
                broadcast=False,
                prepare_only=bool(is_draft),
                headless=False,
            )
            asyncio.run(app.main(), debug=False)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


async def _post_single_x(tweet_text, media_files, cookie_path):
    opts = {
        "headless": False,
        "args": ["--disable-blink-features=AutomationControlled"],
    }
    if LOCAL_CHROME_PATH:
        opts["executable_path"] = LOCAL_CHROME_PATH

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**opts)
        context = await browser.new_context(storage_state=str(cookie_path))
        context = await set_init_script(context)
        page = await context.new_page()
        await page.goto("https://x.com/compose/post", wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(3000)
        if "/login" in page.url or "/i/flow/login" in page.url:
            await context.close()
            await browser.close()
            raise RuntimeError("X 登录态已失效，请在账号管理重新登录")

        if media_files:
            file_input = page.locator('input[type="file"]').first
            await file_input.wait_for(state="attached", timeout=20000)
            await file_input.set_input_files([str(p) for p in media_files[:4]])
            await page.wait_for_timeout(4000)

        box = page.locator('[data-testid="tweetTextarea_0"]').first
        await box.wait_for(state="visible", timeout=20000)
        await box.click()
        await page.keyboard.insert_text(tweet_text)
        await page.wait_for_timeout(1000)

        btn = page.locator('[data-testid="tweetButton"]').first
        await btn.wait_for(state="visible", timeout=15000)
        await btn.click()
        await page.wait_for_timeout(4000)
        await context.storage_state(path=str(cookie_path))
        await context.close()
        await browser.close()


def post_to_x(title, content, files, tags, account_file):
    account_files = [Path(BASE_DIR / "cookiesFile" / f) for f in account_file]
    media_files = [Path(BASE_DIR / "videoFile" / f) for f in (files or []) if (Path(BASE_DIR / "videoFile" / f)).exists()]
    tag_str = " ".join(f"#{t.lstrip('#')}" for t in (tags or []) if t and str(t).strip())
    parts = [p.strip() for p in [title, content, tag_str] if p and str(p).strip()]
    tweet_text = "\n\n".join(parts)
    for cookie in account_files:
        asyncio.run(_post_single_x(tweet_text, media_files, cookie), debug=False)



# post_video("333",["demo.mp4"],"d","d")
# post_video_DouYin("333",["demo.mp4"],"d","d")