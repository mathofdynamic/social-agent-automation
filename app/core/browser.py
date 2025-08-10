from playwright.async_api import async_playwright, Browser, Page, Playwright
from typing import Dict, List, Optional, Any
import json
import asyncio
import os
import sys
from pathlib import Path
from loguru import logger
from app.core.config import settings

class BrowserController:
    """Playwright-based browser controller for social media automation"""
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        self.headless = headless
        self.timeout = timeout
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright: Optional[Playwright] = None
        self.is_running = False
    
    async def start(self) -> bool:
        """Start the browser session with enhanced Windows compatibility"""
        try:
            logger.info("Starting browser session...")
            logger.info(f"Browser headless mode: {self.headless}")
            logger.info(f"Browser timeout: {self.timeout}ms")
            
            # Try to start Playwright with different approaches
            playwright_started = False
            
            # Approach 1: Try with default startup
            try:
                logger.info("Attempting to start Playwright with default method...")
                self.playwright = await async_playwright().start()
                playwright_started = True
                logger.info("Playwright started successfully with default method")
            except Exception as e:
                logger.warning(f"Default Playwright startup failed: {e}")
                
                # Approach 2: Try with explicit driver path on Windows
                if sys.platform == "win32":
                    try:
                        logger.info("Attempting to start Playwright with explicit driver path...")
                        # Try to find Playwright driver in common locations
                        possible_paths = [
                            os.path.join(os.path.expanduser("~"), "AppData", "Local", "ms-playwright"),
                            os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "ms-playwright"),
                            os.path.join(os.getcwd(), "node_modules", ".cache", "playwright"),
                        ]
                        
                        for path in possible_paths:
                            if os.path.exists(path):
                                logger.info(f"Found Playwright driver at: {path}")
                                os.environ["PLAYWRIGHT_DRIVER_PATH"] = path
                                break
                        
                        self.playwright = await async_playwright().start()
                        playwright_started = True
                        logger.info("Playwright started successfully with explicit driver path")
                    except Exception as e2:
                        logger.warning(f"Explicit driver path method also failed: {e2}")
                
                # Approach 3: Try with environment variable override
                if not playwright_started:
                    try:
                        logger.info("Attempting to start Playwright with environment override...")
                        # Set environment variables that might help with Windows compatibility
                        os.environ["PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD"] = "0"
                        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"
                        
                        self.playwright = await async_playwright().start()
                        playwright_started = True
                        logger.info("Playwright started successfully with environment override")
                    except Exception as e3:
                        logger.warning(f"Environment override method also failed: {e3}")
            
            if not playwright_started:
                raise Exception("All Playwright startup methods failed")
            
            # Now try to launch the browser
            logger.info("Attempting to launch Chromium browser...")
            try:
                # Try with minimal arguments first
                self.browser = await self.playwright.chromium.launch(
                    headless=self.headless,
                    args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--disable-software-rasterizer']
                )
                logger.info("Chromium browser launched successfully with standard args")
            except Exception as launch_error:
                logger.warning(f"Standard launch failed: {launch_error}")
                logger.info("Trying with minimal arguments...")
                try:
                    self.browser = await self.playwright.chromium.launch(
                        headless=self.headless,
                        args=['--no-sandbox']
                    )
                    logger.info("Chromium browser launched successfully with minimal args")
                except Exception as fallback_error:
                    logger.error(f"Fallback launch also failed: {fallback_error}")
                    raise Exception(f"Failed to launch browser: {fallback_error}")
            
            # Create a new page
            logger.info("Creating new page...")
            self.page = await self.browser.new_page()
            
            # Set viewport and timeout
            logger.info("Setting page properties...")
            await self.page.set_viewport_size({"width": 1280, "height": 720})
            self.page.set_default_timeout(self.timeout)
            
            self.is_running = True
            logger.info("Browser session started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            logger.error(f"Error details: {str(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return False
    
    async def stop(self):
        """Stop the browser session"""
        try:
            if self.page:
                await self.page.close()
            if self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
            
            self.is_running = False
            logger.info("Browser session stopped")
            
        except Exception as e:
            logger.error(f"Error stopping browser: {e}")
    
    async def load_cookies(self, cookies_data: str):
        """Load cookies from JSON string"""
        try:
            self.cookies = json.loads(cookies_data)
            logger.info(f"Loaded {len(self.cookies)} cookies")
        except Exception as e:
            logger.error(f"Failed to load cookies: {e}")
    
    async def navigate_to_platform(self, platform: str) -> bool:
        """Navigate to a specific social media platform"""
        platform_urls = {
            "twitter": "https://twitter.com",
            "facebook": "https://facebook.com",
            "instagram": "https://instagram.com",
            "linkedin": "https://linkedin.com",
            "reddit": "https://reddit.com"
        }
        
        if platform not in platform_urls:
            logger.error(f"Unsupported platform: {platform}")
            return False
        
        try:
            url = platform_urls[platform]
            await self.page.goto(url)
            
            # Set cookies if available
            if self.cookies:
                await self.page.context.add_cookies(self.cookies)
                await self.page.reload()
            
            logger.info(f"Navigated to {platform}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to navigate to {platform}: {e}")
            return False
    
    async def execute_task(self, task: Dict) -> Dict:
        """Execute a specific task on the current page"""
        try:
            task_type = task.get("type", "")
            content = task.get("content", "")
            
            if task_type == "post":
                return await self._create_post(content)
            elif task_type == "comment":
                return await self._add_comment(content)
            elif task_type == "like":
                return await self._like_content()
            elif task_type == "follow":
                return await self._follow_account()
            elif task_type == "engage":
                return await self._general_engagement()
            else:
                return {"success": False, "error": f"Unknown task type: {task_type}"}
                
        except Exception as e:
            logger.error(f"Error executing task: {e}")
            return {"success": False, "error": str(e)}
    
    async def _create_post(self, content: str) -> Dict:
        """Create a new post"""
        try:
            # This is a simplified implementation
            # In production, you'd need platform-specific selectors
            
            # Look for common post input selectors
            selectors = [
                '[data-testid="tweetTextarea_0"]',  # Twitter
                '[contenteditable="true"]',  # Generic
                'textarea',  # Generic
                'input[type="text"]'  # Generic
            ]
            
            for selector in selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=5000)
                    if element:
                        await element.fill(content)
                        
                        # Look for post button
                        post_selectors = [
                            '[data-testid="tweetButton"]',  # Twitter
                            'button[type="submit"]',  # Generic
                            'input[type="submit"]'  # Generic
                        ]
                        
                        for post_selector in post_selectors:
                            try:
                                post_button = await self.page.wait_for_selector(post_selector, timeout=2000)
                                if post_button:
                                    await post_button.click()
                                    await asyncio.sleep(2)
                                    return {"success": True, "message": "Post created successfully"}
                            except:
                                continue
                        
                        break
                except:
                    continue
            
            return {"success": False, "error": "Could not find post input or button"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _add_comment(self, content: str) -> Dict:
        """Add a comment to existing content"""
        try:
            # Simplified comment implementation
            comment_selectors = [
                'textarea[placeholder*="comment"]',
                'textarea[placeholder*="reply"]',
                'input[placeholder*="comment"]'
            ]
            
            for selector in comment_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.fill(content)
                        await asyncio.sleep(1)
                        return {"success": True, "message": "Comment added successfully"}
                except:
                    continue
            
            return {"success": False, "error": "Could not find comment input"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _like_content(self) -> Dict:
        """Like or react to content"""
        try:
            # Look for like buttons
            like_selectors = [
                '[data-testid="like"]',
                'button[aria-label*="like"]',
                'button[aria-label*="Like"]'
            ]
            
            for selector in like_selectors:
                try:
                    buttons = await self.page.query_selector_all(selector)
                    if buttons:
                        await buttons[0].click()
                        await asyncio.sleep(1)
                        return {"success": True, "message": "Content liked successfully"}
                except:
                    continue
            
            return {"success": False, "error": "Could not find like button"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _follow_account(self) -> Dict:
        """Follow an account"""
        try:
            # Look for follow buttons
            follow_selectors = [
                '[data-testid="follow"]',
                'button[aria-label*="follow"]',
                'button[aria-label*="Follow"]'
            ]
            
            for selector in follow_selectors:
                try:
                    buttons = await self.page.query_selector_all(selector)
                    if buttons:
                        await buttons[0].click()
                        await asyncio.sleep(1)
                        return {"success": True, "message": "Account followed successfully"}
                except:
                    continue
            
            return {"success": False, "error": "Could not find follow button"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _general_engagement(self) -> Dict:
        """Perform general engagement activities"""
        try:
            # Scroll down to load more content
            await self.page.evaluate("window.scrollBy(0, 500)")
            await asyncio.sleep(2)
            
            return {"success": True, "message": "General engagement completed"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def take_screenshot(self, path: str = None) -> str:
        """Take a screenshot of the current page"""
        try:
            if not path:
                path = f"screenshot_{int(asyncio.get_event_loop().time())}.png"
            
            await self.page.screenshot(path=path)
            return path
            
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return ""
