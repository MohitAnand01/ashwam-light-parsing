"""
FoodParser - Extracts food-related signals from journal entries.
"""

import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class FoodItem:
    """Represents a detected food item."""
    name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    meal: str = "unknown"
    confidence: float = 0.7


class FoodParser:
    """
    Extracts food items from text using rule-based parsing.
    
    Handles:
    - Common food names (English + Hinglish)
    - Quantities and units
    - Meal inference (breakfast, lunch, dinner, snack)
    - Skipped meals
    - Plural normalization
    """
    
    # Food lexicon (normalized singular forms)
    FOOD_LEXICON = {
        # Proteins
        'egg', 'chicken', 'fish', 'paneer', 'tofu', 'protein shake',
        # Grains
        'rice', 'bread', 'toast', 'oats', 'pasta', 'noodle', 'roti', 'paratha',
        'khichdi', 'biryani', 'wrap',
        # Indian foods
        'dal', 'chawal', 'dahi', 'curd', 'idli', 'dosa', 'sambar', 'chutney',
        'poha', 'rajma', 'moong dal',
        # Vegetables & Fruits
        'salad', 'banana', 'berry', 'avocado', 'yogurt',
        # Snacks & Others
        'chips', 'cookie', 'pizza', 'sushi', 'coffee', 'tea', 'chai', 'milk',
        'sugar', 'almond', 'ice cream', 'chocolate', 'coke',
        # Compound foods
        'rajma chawal', 'dal chawal', 'egg biryani', 'moong dal dosa',
        'avocado toast', 'chicken wrap', 'fish curry', 'white sauce',
        'diet coke', 'protein shake', 'yogurt bowl'
    }
    
    # Unit words
    UNIT_WORDS = ['cup', 'bowl', 'plate', 'piece', 'slice', 'glass', 'spoon', 'g', 'ml']
    
    # Meal hints
    MEAL_HINTS = {
        'breakfast': ['breakfast', 'morning', 'subah'],
        'lunch': ['lunch', 'afternoon', 'dopahar'],
        'dinner': ['dinner', 'night', 'raat', 'evening'],
        'snack': ['snack', 'tea time', 'post workout', 'workout']
    }
    
    def __init__(self):
        # Build plural mappings
        self.plural_map = {}
        for food in self.FOOD_LEXICON:
            if ' ' not in food:  # Single word foods
                self.plural_map[food + 's'] = food
                self.plural_map[food + 'es'] = food
    
    def parse(self, text: str) -> List[FoodItem]:
        """
        Parse text and extract food items.
        
        Args:
            text: Journal entry text
            
        Returns:
            List of FoodItem objects
        """
        # Check for skipped meals
        if self._is_skipped_meal(text):
            return []
        
        foods = []
        text_lower = text.lower()
        original_text = text_lower  # Keep original for context
        
        # Infer meal type from context
        meal_type = self._infer_meal(text_lower)
        
        # Extract food items
        # First, try compound foods (multi-word)
        for food in sorted(self.FOOD_LEXICON, key=len, reverse=True):
            if ' ' in food and food in text_lower:
                quantity, unit = self._extract_quantity_unit_for_word(original_text, food)
                foods.append(FoodItem(
                    name=food,
                    quantity=quantity,
                    unit=unit,
                    meal=meal_type,
                    confidence=0.8
                ))
                # Remove matched food to avoid double-counting
                text_lower = text_lower.replace(food, '')
        
        # Then, single-word foods
        words = re.findall(r'\b\w+\b', text_lower)
        for word in words:
            # Normalize plural
            normalized = self.plural_map.get(word, word)
            
            if normalized in self.FOOD_LEXICON:
                # Extract quantity/unit from surrounding context
                quantity, unit = self._extract_quantity_unit_for_word(original_text, word)
                
                foods.append(FoodItem(
                    name=normalized,
                    quantity=quantity,
                    unit=unit,
                    meal=meal_type,
                    confidence=0.7
                ))
        
        return foods
    
    def _is_skipped_meal(self, text: str) -> bool:
        """Check if the entry mentions skipping a meal."""
        skip_patterns = ['skip', 'skipped', 'kiya']
        text_lower = text.lower()
        return any(pattern in text_lower for pattern in skip_patterns)
    
    def _infer_meal(self, text: str) -> str:
        """Infer meal type from text context."""
        for meal, hints in self.MEAL_HINTS.items():
            if any(hint in text for hint in hints):
                return meal
        return "unknown"
    
    def _extract_quantity_unit(self, text: str) -> tuple[Optional[float], Optional[str]]:
        """Extract quantity and unit from text."""
        # Pattern: number + optional unit
        # Examples: "2 cups", "1 plate", "500g", "half bowl"
        
        # Handle fractions and words
        text_lower = text.lower()
        quantity = None
        
        if 'half' in text_lower or '1/2' in text_lower or '½' in text_lower:
            quantity = 0.5
        elif 'quarter' in text_lower or '1/4' in text_lower or '¼' in text_lower:
            quantity = 0.25
        else:
            # Look for numbers (including patterns like "1 plate", "2 eggs")
            match = re.search(r'\b(\d+(?:\.\d+)?)\s*(?:' + '|'.join(self.UNIT_WORDS) + r')?', text_lower)
            if match:
                quantity = float(match.group(1))
        
        # Extract unit
        unit = None
        for unit_word in self.UNIT_WORDS:
            # Match unit word as whole word
            if re.search(r'\b' + unit_word + r'\b', text_lower):
                unit = unit_word
                break
        
        return quantity, unit
    
    def _extract_quantity_unit_for_word(self, text: str, word: str) -> tuple[Optional[float], Optional[str]]:
        """Extract quantity and unit for a specific food word."""
        # Look for patterns like "2 eggs", "1 toast", "half banana", "idli (3)", "rajma chawal, 1 plate"
        
        # Pattern 1: number/fraction + optional unit + word
        pattern1 = r'(\d+(?:\.\d+)?|half|quarter)\s*(' + '|'.join(self.UNIT_WORDS) + r')?\s*' + re.escape(word)
        match = re.search(pattern1, text.lower())
        
        if match:
            qty_str = match.group(1)
            unit = match.group(2)
            
            # Convert quantity
            if qty_str == 'half':
                quantity = 0.5
            elif qty_str == 'quarter':
                quantity = 0.25
            else:
                quantity = float(qty_str)
            
            return quantity, unit
        
        # Pattern 2: word + (number) - handles "idli (3)"
        pattern2 = re.escape(word) + r'\s*\((\d+(?:\.\d+)?)\)'
        match = re.search(pattern2, text.lower())
        
        if match:
            quantity = float(match.group(1))
            return quantity, None
        
        # Pattern 3: word + comma/punctuation + number + unit - handles "rajma chawal, 1 plate"
        pattern3 = re.escape(word) + r'[,\s]+(\d+(?:\.\d+)?)\s*(' + '|'.join(self.UNIT_WORDS) + r')'
        match = re.search(pattern3, text.lower())
        
        if match:
            quantity = float(match.group(1))
            unit = match.group(2)
            return quantity, unit
        
        return None, None


# Helper function for serialization
def serialize_food_items(foods: List[FoodItem]) -> List[dict]:
    """Convert FoodItem objects to dictionaries for JSON serialization."""
    return [
        {
            "name": food.name,
            "quantity": food.quantity,
            "unit": food.unit,
            "meal": food.meal,
            "confidence": food.confidence
        }
        for food in foods
    ]