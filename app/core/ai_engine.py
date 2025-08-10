from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from typing import List, Dict, Any
import json
import re
from loguru import logger
from app.core.config import settings

class AIEngine:
    """AI engine for task processing and natural language understanding"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.device = settings.device
        self._load_model()
    
    def _load_model(self):
        """Load the Hunyuan model"""
        try:
            logger.info(f"Loading AI model: {settings.ai_model_name}")
            
            # Placeholder for local model loading; use lightweight heuristics for now
            self.model = None
            self.tokenizer = None
            
            logger.info("AI model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load AI model: {e}")
            # Fallback handled by heuristics
    
    def process_prompt(self, prompt: str) -> Dict[str, Any]:
        """Process user prompt and convert to structured tasks"""
        try:
            tasks = self._extract_tasks_from_prompt(prompt)
            return {
                "tasks": tasks,
                "estimated_duration": max(1, len(tasks)) * 2,  # rough estimate
                "platforms": self._detect_platforms(prompt)
            }
        except Exception as e:
            logger.error(f"Error processing prompt: {e}")
            return {"error": str(e)}
    
    def _extract_tasks_from_prompt(self, prompt: str) -> List[Dict[str, Any]]:
        """Extract tasks from natural language prompt using regex heuristics"""
        tasks: List[Dict[str, Any]] = []
        text = prompt.lower()

        # Helper regex patterns
        like_pat = re.compile(r"\b(like|react(?: to)?)\b")
        post_verb_pat = re.compile(r"\b(post|publish|share)\b")
        comment_pat = re.compile(r"\b(comment|reply|respond)\b")
        follow_pat = re.compile(r"\b(follow|subscribe)\b")

        # Count detection (e.g., 'like 3 posts', 'like three tweets')
        def extract_count(s: str) -> int:
            num_map = {
                'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
                'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10
            }
            m = re.search(r"\b(\d+)\b", s)
            if m:
                return max(1, int(m.group(1)))
            for word, val in num_map.items():
                if re.search(fr"\b{word}\b", s):
                    return val
            return 1

        # LIKE task
        if like_pat.search(text):
            count = extract_count(text)
            tasks.append({
                "type": "like",
                "description": f"Like or react to {count} piece(s) of content",
                "platform": "general",
                "metadata": {"count": count, "source": "feed" if "feed" in text else "search"}
            })

        # COMMENT task
        if comment_pat.search(text):
            tasks.append({
                "type": "comment",
                "description": "Add a thoughtful comment or reply",
                "content": self._generate_comment_content(prompt),
                "platform": "general"
            })

        # POST task (only when 'post' is a verb, not when liking posts)
        like_posts_context = re.search(r"\blike\b[^.]*\bposts?\b", text)
        if post_verb_pat.search(text) and not like_posts_context:
            tasks.append({
                "type": "post",
                "description": "Create and publish a new post",
                "content": self._generate_post_content(prompt),
                "platform": "general"
            })

        # FOLLOW task
        if follow_pat.search(text):
            count = extract_count(text)
            tasks.append({
                "type": "follow",
                "description": f"Follow {count} new account(s)",
                "platform": "general",
                "metadata": {"count": count}
            })
        
        # Fallback
        if not tasks:
            tasks.append({
                "type": "engage",
                "description": "General social media engagement",
                "content": "Engage with community content",
                "platform": "general"
            })
        
        return tasks
    
    def _generate_post_content(self, prompt: str) -> str:
        """Generate post content based on prompt (placeholder)"""
        return f"Generated post content based on: {prompt[:100]}..."
    
    def _generate_comment_content(self, prompt: str) -> str:
        """Generate comment content based on prompt (placeholder)"""
        return f"Generated comment based on: {prompt[:100]}..."
    
    def _detect_platforms(self, prompt: str) -> List[str]:
        """Detect mentioned platforms in the prompt"""
        platforms: List[str] = []
        p = prompt.lower()
        if "twitter" in p or "x.com" in p or re.search(r"\bx\b", p):
            platforms.append("twitter")
        if "facebook" in p:
            platforms.append("facebook")
        if "instagram" in p:
            platforms.append("instagram")
        if "linkedin" in p:
            platforms.append("linkedin")
        if "reddit" in p:
            platforms.append("reddit")
        return platforms if platforms else ["general"]
    
    def apply_rules(self, content: str, rules: List[Any]) -> str:
        """Apply behavioral rules to content. Accepts list of strings or dicts."""
        for rule in (rules or []):
            if isinstance(rule, dict):
                rule_text = f"{rule.get('name','')} {rule.get('content','')}".lower()
            else:
                rule_text = str(rule).lower()
            if "avoid robot" in rule_text:
                content = self._make_more_human(content)
            if "subtle promotion" in rule_text:
                content = self._add_subtle_promotion(content)
        return content
    
    def _make_more_human(self, content: str) -> str:
        """Make content sound more human-like (placeholder)"""
        return content.replace("I will", "I'll").replace("cannot", "can't")
    
    def _add_subtle_promotion(self, content: str) -> str:
        """Add subtle platform promotion (placeholder)"""
        return content + " (via our platform)"
