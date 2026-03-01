#!/usr/bin/env python3
"""
Daily Planner PDF Generator for Onyx Boox
Generates printable/e-ink friendly daily planner pages with:
- Auto-filled dates
- Day-specific recurring items
- Customizable categories
"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from datetime import datetime, timedelta
from pathlib import Path
import json

# ============================================================================
# CONFIGURATION - Edit this section to customize your planner
# ============================================================================

CONFIG = {
    # Output settings
    "output_folder": "planners",
    "filename_format": "planner_{start_date}_to_{end_date}.pdf",  # or "daily_{date}.pdf" for individual files
    "combine_into_single_pdf": True,  # True = one PDF with all days, False = separate PDFs
    
    # Page settings
    "page_size": A4,
    "margin_left": 5 * mm,
    "margin_right": 5 * mm,
    "margin_top": 15 * mm,
    "margin_bottom": 15 * mm,
    
    # Time grid settings
    "start_hour": 6,
    "end_hour": 24,
    
    # Bottom categories (customize names and layout)
    "categories": [
        {"name": "Private", "number": 1},
        {"name": "Mizuho", "number": 2},
        {"name": "Sea", "number": 3},
    ],
    
    # Recurring items by day of week (0=Monday, 6=Sunday)
    # Format: {day_number: {"category_name": ["task1", "task2"], ...}}
    "recurring_items": {
        0: {  # Monday
            "Private": ["Orbitrek"],
        },
        1: {  # Tuesday
            "Private": ["Strength training"],
        },
        2: {  # Wednesday
            "Private": ["Orbitrek"],
        },
        3: {  # Thursday
            "Private": ["Strength training"],
        },
        4: {  # Friday
            "Private": ["Orbitrek"],
            "Mizuho": ["Timesheet"],
        },
        5: {  # Saturday
            "Private": ["Long walks / Cardio"],
        },
        6: {  # Sunday
            "Private": ["Long walks / Cardio", "Review last week", "Plan next week"],
        },
    },

    # Daily recurring items (appear every day)
    # Format: {"category_name": ["task1", "task2"], ...}
    "daily_items": {
        "Private": ["Warmup", "Meditation", "Book"],
    },
    
    # Visual settings
    "font_name": "Helvetica",
    "font_size_date": 12,
    "font_size_time": 7,
    "font_size_category": 11,
    "font_size_items": 8,
    "line_width_grid": 0.5,
    "line_width_category": 0.75,
}


# ============================================================================
# GENERATOR CODE - You typically don't need to edit below this line
# ============================================================================

def draw_time_grid(c, x, y, width, height, config):
    """Draw the time grid with 10-minute blocks (6 blocks per hour)."""

    start_hour = config["start_hour"]
    end_hour = config["end_hour"]
    total_hours = end_hour - start_hour

    # Grid dimensions: 12 columns (6 per hour × 2 hours) × 9 rows (18 hours / 2)
    # Each cell = 10 minutes, each row = 2 hours
    cols = 12
    rows = 9

    cell_width = width / cols
    cell_height = height / rows

    # Draw outer border
    c.setLineWidth(config["line_width_grid"])
    c.rect(x, y, width, height)

    # Draw vertical lines
    for i in range(1, cols):
        c.line(x + i * cell_width, y, x + i * cell_width, y + height)

    # Draw horizontal lines
    for i in range(1, rows):
        c.line(x, y + i * cell_height, x + width, y + i * cell_height)

    # Time labels: place at the start of each hour (every 6 columns = 1 hour)
    # Each row represents 2 hours, so 2 time labels per row
    c.setFont(config["font_name"], config["font_size_time"])

    for row in range(rows):
        # First hour of the row (left side)
        hour1 = start_hour + (row * 2)
        label_x1 = x + 2
        label_y1 = y + height - (row + 1) * cell_height + cell_height - 10
        c.drawString(label_x1, label_y1, f"{hour1}:00")

        # Second hour of the row (middle)
        hour2 = hour1 + 1
        label_x2 = x + 6 * cell_width + 2
        label_y2 = label_y1
        c.drawString(label_x2, label_y2, f"{hour2}:00")

    return cell_height  # Return for positioning items


def draw_categories(c, x, y, width, height, config, date=None):
    """Draw the bottom category boxes matching the original template layout."""
    
    categories = config["categories"]
    
    # Layout: Two columns, 50/50 split, sharing borders
    # Left: Private (full height)
    # Right: Mizuho (top 50%) and Sea (bottom 50%)
    
    left_width = width * 0.5
    right_width = width * 0.5
    
    # Right column split - equal heights
    sea_height = height * 0.5
    skf_height = height * 0.5
    
    c.setLineWidth(config["line_width_category"])
    c.setFont(config["font_name"], config["font_size_category"])
    
    # Draw outer border for entire section
    c.rect(x, y, width, height)
    
    # Vertical divider between left and right columns
    c.line(x + left_width, y, x + left_width, y + height)
    
    # Horizontal divider in right column (between Mizuho and Sea)
    c.line(x + left_width, y + sea_height, x + width, y + sea_height)
    
    # Labels with circled numbers
    # ① Private - top left of left box
    c.drawString(x + 5, y + height - 15, f"① {categories[0]['name']}")
    
    # ② Mizuho - top left of right-top box
    right_x = x + left_width
    c.drawString(right_x + 5, y + height - 15, f"② {categories[1]['name']}")
    
    # ③ Sea - top left of right-bottom box
    c.drawString(right_x + 5, y + sea_height - 15, f"③ {categories[2]['name']}")
    
    # Draw recurring items if date is provided
    if date:
        from calendar import monthrange

        day_of_week = date.weekday()
        day_items = config["recurring_items"].get(day_of_week, {})
        daily_items = config["daily_items"]

        c.setFont(config["font_name"], config["font_size_items"])
        c.setFillColorRGB(0.3, 0.3, 0.3)  # Gray text for recurring items

        # Merge daily items with day-specific items
        all_items = {}
        for cat_name, tasks in daily_items.items():
            all_items[cat_name] = list(tasks)
        for cat_name, tasks in day_items.items():
            if cat_name in all_items:
                all_items[cat_name].extend(tasks)
            else:
                all_items[cat_name] = list(tasks)

        # Add monthly review tasks if it's the last day of the month
        last_day_of_month = monthrange(date.year, date.month)[1]
        if date.day == last_day_of_month:
            if categories[0]['name'] in all_items:
                all_items[categories[0]['name']].extend(["Review month", "Plan next month"])
            else:
                all_items[categories[0]['name']] = ["Review month", "Plan next month"]
        
        # Draw items in each category
        item_y_offset = 30  # Start below the label
        
        for cat_name, tasks in all_items.items():
            if cat_name == categories[0]['name']:  # Private (left box)
                for i, task in enumerate(tasks):
                    c.drawString(x + 10, y + height - item_y_offset - (i * 14), f"• {task}")
            elif cat_name == categories[1]['name']:  # Mizuho (right-top)
                for i, task in enumerate(tasks):
                    c.drawString(right_x + 10, y + height - item_y_offset - (i * 14), f"• {task}")
            elif cat_name == categories[2]['name']:  # Sea (right-bottom)
                for i, task in enumerate(tasks):
                    c.drawString(right_x + 10, y + sea_height - item_y_offset - (i * 14), f"• {task}")
        
        c.setFillColorRGB(0, 0, 0)  # Reset to black


def create_daily_page(c, date, config):
    """Create a single daily planner page."""
    
    width, height = config["page_size"]
    margin_left = config["margin_left"]
    margin_right = config["margin_right"]
    margin_top = config["margin_top"]
    margin_bottom = config["margin_bottom"]
    
    content_width = width - margin_left - margin_right
    content_height = height - margin_top - margin_bottom
    
    # Draw date header
    c.setFont(config["font_name"], config["font_size_date"])
    date_str = date.strftime("%A, %B %d, %Y")
    date_text = f"{date_str}"
    date_width = c.stringWidth(date_text, config["font_name"], config["font_size_date"])
    c.drawString(width - margin_right - date_width, height - margin_top + 5, date_text)
    
    # Calculate section heights - time grid is smaller, categories take more space
    grid_height = content_height * 0.32
    category_height = content_height * 0.65
    gap = content_height * 0.03
    
    # Draw time grid
    grid_y = margin_bottom + category_height + gap
    draw_time_grid(c, margin_left, grid_y, content_width, grid_height, config)
    
    # Draw categories with recurring items
    draw_categories(c, margin_left, margin_bottom, content_width, category_height, config, date)


def generate_planners(start_date, num_days, config=CONFIG):
    """Generate planner PDFs for the specified date range."""
    
    output_folder = Path(config["output_folder"])
    output_folder.mkdir(exist_ok=True)
    
    if config["combine_into_single_pdf"]:
        # Single PDF with all days
        end_date = start_date + timedelta(days=num_days - 1)
        filename = config["filename_format"].format(
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d")
        )
        filepath = output_folder / filename
        
        c = canvas.Canvas(str(filepath), pagesize=config["page_size"])
        
        for i in range(num_days):
            current_date = start_date + timedelta(days=i)
            create_daily_page(c, current_date, config)
            if i < num_days - 1:
                c.showPage()
        
        c.save()
        print(f"Generated: {filepath}")
        return [filepath]
    
    else:
        # Separate PDF for each day
        files = []
        for i in range(num_days):
            current_date = start_date + timedelta(days=i)
            filename = f"daily_{current_date.strftime('%Y-%m-%d')}.pdf"
            filepath = output_folder / filename
            
            c = canvas.Canvas(str(filepath), pagesize=config["page_size"])
            create_daily_page(c, current_date, config)
            c.save()

            files.append(filepath)
            print(f"Generated: {filepath}")
        
        return files


def generate_week(start_date=None, config=CONFIG):
    """Generate a week of planners starting from the given date (default: next Monday)."""
    if start_date is None:
        today = datetime.now().date()
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        start_date = today + timedelta(days=days_until_monday)
    
    return generate_planners(start_date, 7, config)


def generate_month(year, month, config=CONFIG):
    """Generate planners for an entire month."""
    from calendar import monthrange
    
    start_date = datetime(year, month, 1).date()
    num_days = monthrange(year, month)[1]
    
    return generate_planners(start_date, num_days, config)


# ============================================================================
# MAIN - Example usage
# ============================================================================

if __name__ == "__main__":
    from datetime import date

    print("=" * 50)
    print("Daily Planner Generator for Onyx Boox")
    print("=" * 50)

    # Generate March 2026
    print(f"\nGenerating planners for March 2026...")
    files = generate_month(2026, 3)

    print(f"\nDone! Generated {len(files)} file(s)")
    print(f"  Output folder: {CONFIG['output_folder']}/")

    # Uncomment below for other options:
    # generate_week()  # Next week starting Monday
    # generate_planners(date.today(), 7)  # Next 7 days
