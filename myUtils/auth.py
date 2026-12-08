import asyncio
import configparser
import os

from playwright.async_api import async_playwright
from xhs import XhsClient

from conf import BASE_DIR, LOCAL_CHROME_HEADLESS, LOCAL_CHROME_PATH
from utils.base_social_media import set_init_script
from utils.log import tencent_logger, kuaishou_logger, douyin_logger
from pathlib import Path
from uploader.xhs_uploader.main import sign_local
from uploader.wechat_uploader.session import check_wechat_account


def _launch_options():
    opts = {"headless": True}
    if LOCAL_CHROME_PATH:
        opts["executable_path"] = LOCAL_CHROME_PATH
    return opts


async def cookie_auth_douyin(account_file):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**_launch_options())
        context = await browser.new_context(storage_state=account_file)
        context = await set_init_script(context)
        # 创建一个新的页面
        page = await context.new_page()
        # 访问指定的 URL
        await page.goto("https://creator.douyin.com/creator-micro/content/upload")
        try:
            await page.wait_for_url("https://creator.douyin.com/creator-micro/content/upload", timeout=5000)
            # 2024.06.17 抖音创作者中心改版
            # 判断
            # 等待“扫码登录”元素出现，超时 5 秒（如果 5 秒没出现，说明 cookie 有效）
            try:
                await page.get_by_text("扫码登录").wait_for(timeout=5000)
                douyin_logger.error("[+] cookie 失效，需要扫码登录")
                return False
            except:
                douyin_logger.success("[+]  cookie 有效")
                return True
        except:
            douyin_logger.error("[+] 等待5秒 cookie 失效")
            await context.close()
            await browser.close()
            return False


async def cookie_auth_tencent(account_file):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**_launch_options())
        context = await browser.new_context(storage_state=account_file)
        context = await set_init_script(context)
        # 创建一个新的页面
        page = await context.new_page()
        # 访问指定的 URL
        await page.goto("https://channels.weixin.qq.com/platform/post/create")
        try:
            await page.wait_for_selector('div.title-name:has-text("微信小店")', timeout=5000)  # 等待5秒
            tencent_logger.error("[+] 等待5秒 cookie 失效")
            return False
        except:
            tencent_logger.success("[+] cookie 有效")
            return True


async def cookie_auth_ks(account_file):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**_launch_options())
        context = await browser.new_context(storage_state=account_file)
        context = await set_init_script(context)
        # 创建一个新的页面
        page = await context.new_page()
        # 访问指定的 URL
        await page.goto("https://cp.kuaishou.com/article/publish/video")
        try:
            await page.wait_for_selector("div.names div.container div.name:text('机构服务')", timeout=5000)  # 等待5秒

            kuaishou_logger.info("[+] 等待5秒 cookie 失效")
            return False
        except:
            kuaishou_logger.success("[+] cookie 有效")
            return True


async def cookie_auth_xhs(account_file):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**_launch_options())
        context = await browser.new_context(storage_state=account_file)
        context = await set_init_script(context)
        page = await context.new_page()
        await page.goto("https://creator.xiaohongshu.com/publish/publish?from=homepage&target=video", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        is_login_page = "login" in page.url
        has_login_box = await page.locator("div[class*='login-box']").count() > 0
        await context.close()
        await browser.close()
        if is_login_page or has_login_box:
            print("[+] cookie 失效")
            return False
        print("[+] cookie 有效")
        return True


async def cookie_auth_wechat(account_file):
    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(**_launch_options())
            context = await browser.new_context(storage_state=str(account_file))
            context = await set_init_script(context)
            page = await context.new_page()
            await page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(2000)
            ok = "token=" in page.url and "/cgi-bin/home" in page.url
            await context.close()
            await browser.close()
            print("[+] 微信公众号 cookie 有效" if ok else "[+] 微信公众号 cookie 失效")
            return ok
    except Exception as e:
        print(f"[+] 微信公众号 cookie 校验异常: {e}")
        return False


async def cookie_auth_x(account_file):
    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(**_launch_options())
            context = await browser.new_context(storage_state=str(account_file))
            context = await set_init_script(context)
            page = await context.new_page()
            await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(3000)
            is_login = "/login" in page.url or "/i/flow/login" in page.url
            await context.close()
            await browser.close()
            return not is_login
    except Exception as e:
        print(f"[+] X cookie 校验异常: {e}")
        return False


async def check_cookie(type, file_path):
    match type:
        # 小红书
        case 1:
            return await cookie_auth_xhs(Path(BASE_DIR / "cookiesFile" / file_path))
        # 视频号
        case 2:
            return await cookie_auth_tencent(Path(BASE_DIR / "cookiesFile" / file_path))
        # 抖音
        case 3:
            return await cookie_auth_douyin(Path(BASE_DIR / "cookiesFile" / file_path))
        # 快手
        case 4:
            return await cookie_auth_ks(Path(BASE_DIR / "cookiesFile" / file_path))
        # 微信公众号
        case 5:
            return await cookie_auth_wechat(Path(BASE_DIR / "cookiesFile" / file_path))
        # X (Twitter)
        case 6:
            return await cookie_auth_x(Path(BASE_DIR / "cookiesFile" / file_path))
        case _:
            return False

# a = asyncio.run(check_cookie(1,"3a6cfdc0-3d51-11f0-8507-44e51723d63c.json"))
# print(a)
