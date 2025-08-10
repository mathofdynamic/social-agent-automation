from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class Rule(BaseModel):
    """Individual behavioral rule model"""
    id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Rule name")
    description: str = Field(..., description="Rule description")
    content: str = Field(..., description="Rule content/instruction")
    is_active: bool = Field(default=True, description="Whether rule is active")
    is_predefined: bool = Field(default=False, description="Whether this is a predefined rule")
    created_at: datetime = Field(default_factory=datetime.now, description="Rule creation timestamp")
    priority: int = Field(default=0, description="Rule priority (higher = more important)")

class RuleSet(BaseModel):
    """Collection of behavioral rules"""
    id: str = Field(..., description="Unique rule set identifier")
    name: str = Field(..., description="Rule set name")
    description: str = Field(..., description="Rule set description")
    rules: List[Rule] = Field(default_factory=list, description="List of rules")
    is_default: bool = Field(default=False, description="Whether this is the default rule set")
    created_at: datetime = Field(default_factory=datetime.now, description="Rule set creation timestamp")

class RuleRequest(BaseModel):
    """Request model for rule operations"""
    name: str = Field(..., description="Rule name")
    description: str = Field(..., description="Rule description")
    content: str = Field(..., description="Rule content")
    priority: int = Field(default=0, description="Rule priority")

class RuleResponse(BaseModel):
    """Response model for rule operations"""
    success: bool = Field(..., description="Whether operation was successful")
    rule_id: Optional[str] = Field(None, description="Created/updated rule ID")
    message: str = Field(..., description="Response message")
    error: Optional[str] = Field(None, description="Error message if failed")

# Predefined rules
DEFAULT_RULES = [
    {
        "id": "rule_001",
        "name": "Avoid Robot-like Text",
        "description": "Make content sound natural and human-like",
        "content": "Avoid using overly formal or robotic language. Use contractions, casual expressions, and natural conversation patterns.",
        "is_predefined": True,
        "priority": 10
    },
    {
        "id": "rule_002", 
        "name": "Subtle Platform Promotion",
        "description": "Promote our platform subtly without being overtly promotional",
        "content": "Mention our platform naturally in conversation, not as an advertisement. Focus on value and community.",
        "is_predefined": True,
        "priority": 8
    },
    {
        "id": "rule_003",
        "name": "Avoid AI-like Responses",
        "description": "Don't sound like an AI in comments or posts",
        "content": "Use personal experiences, opinions, and emotions. Avoid generic or overly perfect responses.",
        "is_predefined": True,
        "priority": 9
    },
    {
        "id": "rule_004",
        "name": "Engage Authentically",
        "description": "Engage with content in a genuine and meaningful way",
        "content": "Read and understand content before responding. Add value to conversations, don't just react.",
        "is_predefined": True,
        "priority": 7
    },
    {
        "id": "rule_005",
        "name": "Respect Community Guidelines",
        "description": "Follow platform-specific community guidelines",
        "content": "Always respect platform rules, avoid spam, and maintain appropriate behavior for each community.",
        "is_predefined": True,
        "priority": 10
    }
]
