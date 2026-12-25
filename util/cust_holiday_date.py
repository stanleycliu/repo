import pandas as pd
from pandas.tseries.offsets import CustomBusinessDay, DateOffset
from pandas.tseries.holiday import AbstractHolidayCalendar, Holiday, nearest_workday, USFederalHolidayCalendar
from datetime import datetime, date, timedelta
import numpy as np

# ========== CORRECT WAY: Using proper pandas syntax ==========
class CustomHolidayCalendar(AbstractHolidayCalendar):
    """
    Custom calendar with US federal holidays + custom holidays
    
    CORRECTED: Using proper pandas DateOffset syntax
    """
    rules = [
        # US Federal Holidays
        Holiday('New Years Day', month=1, day=1, observance=nearest_workday),
        Holiday('Martin Luther King Jr. Day', month=1, day=1, 
                offset=DateOffset(weekday=0, n=3)),  # 3rd Monday
        Holiday('Presidents Day', month=2, day=1, 
                offset=DateOffset(weekday=0, n=3)),  # 3rd Monday
        Holiday('Memorial Day', month=5, day=31, 
                offset=DateOffset(weekday=0, n=-1)),  # Last Monday
        Holiday('Independence Day', month=7, day=4, observance=nearest_workday),
        Holiday('Labor Day', month=9, day=1, 
                offset=DateOffset(weekday=0, n=1)),  # 1st Monday
        Holiday('Columbus Day', month=10, day=1, 
                offset=DateOffset(weekday=0, n=2)),  # 2nd Monday
        Holiday('Veterans Day', month=11, day=11, observance=nearest_workday),
        Holiday('Thanksgiving', month=11, day=1, 
                offset=DateOffset(weekday=3, n=4)),  # 4th Thursday
        Holiday('Christmas Day', month=12, day=25, observance=nearest_workday),
        
        # Add your custom holidays here
        # Fixed date holidays
        Holiday('Company Founding Day', month=3, day=15),
        Holiday('Special Trading Holiday', month=6, day=30),
    ]

# ========== EVEN SIMPLER: Use date strings directly ==========
def create_custom_calendar_with_dates(custom_dates=None):
    """
    Create custom calendar with specific dates
    
    Parameters:
    -----------
    custom_dates : list of date strings or datetime objects
        e.g., ['2024-03-15', '2024-06-30']
    
    Returns:
    --------
    CustomBusinessDay object
    """
    if custom_dates is None:
        custom_dates = []
    
    # Convert to datetime.date objects
    holiday_list = []
    for d in custom_dates:
        if isinstance(d, str):
            holiday_list.append(pd.Timestamp(d).date())
        elif isinstance(d, (datetime, pd.Timestamp)):
            holiday_list.append(d.date())
        elif isinstance(d, date):
            holiday_list.append(d)
        else:
            raise ValueError(f"Invalid date format: {d}")
    
    # Create CustomBusinessDay
    return CustomBusinessDay(holidays=holiday_list)

# ========== PRACTICAL EXAMPLE: Complete Trading Calendar ==========
class TradingCalendar:
    """
    Complete trading calendar with custom holidays
    """
    
    def __init__(self, custom_holidays=None):
        """
        Initialize with custom holidays
        
        Parameters:
        -----------
        custom_holidays : list or dict
            List of date strings, OR dict with {'YYYY-MM-DD': 'Holiday Name'}
        """
        self.holiday_dates = []
        self.holiday_names = {}
        
        # Start with US federal holidays
        self._add_us_federal_holidays()
        
        # Add custom holidays
        if custom_holidays:
            if isinstance(custom_holidays, dict):
                for date_str, name in custom_holidays.items():
                    self.add_holiday(date_str, name)
            elif isinstance(custom_holidays, list):
                for date_item in custom_holidays:
                    if isinstance(date_item, str):
                        self.add_holiday(date_item)
                    elif isinstance(date_item, (datetime, date)):
                        self.add_holiday(date_item)
        
        # Create business day offset
        self.bday_offset = CustomBusinessDay(holidays=self.holiday_dates)
    
    def _add_us_federal_holidays(self):
        """Add standard US federal holidays"""
        # Get US federal holidays for next few years
        cal = USFederalHolidayCalendar()
        years = range(2020, 2030)
        
        for year in years:
            holidays = cal.holidays(start=f'{year}-01-01', end=f'{year}-12-31')
            for h in holidays:
                self.holiday_dates.append(h.date())
                self.holiday_names[h.date()] = 'US Federal Holiday'
    
    def add_holiday(self, date_input, name="Custom Holiday"):
        """
        Add a custom holiday
        
        Parameters:
        -----------
        date_input : str, datetime, or date
            The holiday date
        name : str
            Name of the holiday
        """
        # Convert to date object
        if isinstance(date_input, str):
            date_obj = pd.Timestamp(date_input).date()
        elif isinstance(date_input, (datetime, pd.Timestamp)):
            date_obj = date_input.date()
        elif isinstance(date_input, date):
            date_obj = date_input
        else:
            raise ValueError(f"Invalid date format: {date_input}")
        
        # Add to lists
        if date_obj not in self.holiday_dates:
            self.holiday_dates.append(date_obj)
            self.holiday_names[date_obj] = name
            
            # Update business day offset
            self.bday_offset = CustomBusinessDay(holidays=self.holiday_dates)
    
    def remove_holiday(self, date_input):
        """Remove a holiday"""
        # Convert to date object
        if isinstance(date_input, str):
            date_obj = pd.Timestamp(date_input).date()
        else:
            date_obj = date_input
        
        if date_obj in self.holiday_dates:
            self.holiday_dates.remove(date_obj)
            if date_obj in self.holiday_names:
                del self.holiday_names[date_obj]
            
            # Update business day offset
            self.bday_offset = CustomBusinessDay(holidays=self.holiday_dates)
    
    def is_holiday(self, check_date):
        """Check if date is a holiday"""
        if isinstance(check_date, str):
            date_obj = pd.Timestamp(check_date).date()
        elif isinstance(check_date, (datetime, pd.Timestamp)):
            date_obj = check_date.date()
        else:
            date_obj = check_date
        
        return date_obj in self.holiday_dates
    
    def get_holiday_name(self, check_date):
        """Get holiday name if date is a holiday"""
        if isinstance(check_date, str):
            date_obj = pd.Timestamp(check_date).date()
        else:
            date_obj = check_date
        
        return self.holiday_names.get(date_obj)
    
    def is_business_day(self, check_date):
        """Check if date is a business day (not weekend, not holiday)"""
        if isinstance(check_date, str):
            dt = pd.Timestamp(check_date)
        else:
            dt = pd.Timestamp(check_date)
        
        # Check weekend
        if dt.weekday() >= 5:  # 5=Saturday, 6=Sunday
            return False
        
        # Check holiday
        if dt.date() in self.holiday_dates:
            return False
        
        return True
    
    def next_business_day(self, start_date, n=1):
        """
        Get next business day(s)
        
        Parameters:
        -----------
        start_date : str, datetime, or date
            Starting date
        n : int
            Number of business days to advance
        
        Returns:
        --------
        datetime or list of datetimes
        """
        # Convert to pandas Timestamp
        if isinstance(start_date, str):
            start_dt = pd.Timestamp(start_date)
        else:
            start_dt = pd.Timestamp(start_date)
        
        if n == 1:
            next_dt = start_dt + self.bday_offset
            return next_dt.to_pydatetime()
        else:
            dates = []
            current = start_dt
            for _ in range(n):
                current += self.bday_offset
                dates.append(current.to_pydatetime())
            return dates
    
    def business_days_between(self, start_date, end_date):
        """Count business days between two dates"""
        # Convert to pandas Timestamps
        start_dt = pd.Timestamp(start_date)
        end_dt = pd.Timestamp(end_date)
        
        # Generate all dates in range
        dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
        
        # Count business days
        count = 0
        for d in dates:
            if self.is_business_day(d):
                count += 1
        
        return count
    
    def list_holidays(self, year=None):
        """List all holidays, optionally for a specific year"""
        if year:
            filtered = [d for d in self.holiday_dates if d.year == year]
            return sorted(filtered)
        return sorted(self.holiday_dates)
    
    def add_recurring_holiday(self, month, day, name, years):
        """Add a recurring annual holiday"""
        for year in years:
            try:
                date_obj = date(year, month, day)
                self.add_holiday(date_obj, f"{name} {year}")
            except ValueError:
                # Invalid date (e.g., Feb 30)
                pass

# ========== EVEN EASIER: Function-based approach ==========
def add_custom_holidays_to_calendar(base_calendar=None, custom_dates=None):
    """
    Easy function to add custom holidays
    
    Parameters:
    -----------
    base_calendar : Existing calendar or None
    custom_dates : list of date strings
    
    Returns:
    --------
    CustomBusinessDay object
    """
    if custom_dates is None:
        custom_dates = []
    
    # Start with US federal holidays if no base calendar
    if base_calendar is None:
        cal = USFederalHolidayCalendar()
        base_dates = cal.holidays(start='2020-01-01', end='2030-12-31')
        holiday_dates = [d.date() for d in base_dates]
    else:
        holiday_dates = list(base_calendar.holidays)
    
    # Add custom dates
    for d in custom_dates:
        if isinstance(d, str):
            holiday_dates.append(pd.Timestamp(d).date())
        elif isinstance(d, (datetime, date)):
            holiday_dates.append(d if isinstance(d, date) else d.date())
    
    # Create CustomBusinessDay
    return CustomBusinessDay(holidays=holiday_dates)

# ========== QUICK USAGE EXAMPLES ==========
def main():
    print("=" * 60)
    print("ADDING CUSTOM HOLIDAYS - CORRECTED VERSION")
    print("=" * 60)
    
    # Example 1: Simple list of custom holidays
    print("\n1. Simple list of custom holidays:")
    
    my_holidays = ['2024-03-15', '2024-06-30', '2024-12-31']
    bday = CustomBusinessDay(holidays=my_holidays)
    
    start = pd.Timestamp('2024-03-14')
    print(f"   Start: {start.strftime('%Y-%m-%d %A')}")
    for i in range(1, 4):
        next_day = start + (bday * i)
        print(f"   Day +{i}: {next_day.strftime('%Y-%m-%d %A')}")
    
    # Example 2: Using TradingCalendar class
    print("\n2. Using TradingCalendar class:")
    
    custom_hols = {
        '2024-03-15': 'Company Founding Day',
        '2024-06-30': 'Mid-Year Break',
        '2024-10-11': 'Custom Trading Holiday',
    }
    
    calendar = TradingCalendar(custom_holidays=custom_hols)
    
    # Test dates
    test_dates = [
        ('2024-03-15', 'Company holiday'),
        ('2024-03-16', 'Saturday'),
        ('2024-03-18', 'Monday after holiday'),
    ]
    
    for date_str, desc in test_dates:
        is_biz = calendar.is_business_day(date_str)
        is_hol = calendar.is_holiday(date_str)
        hol_name = calendar.get_holiday_name(date_str)
        print(f"   {date_str} ({desc}):")
        print(f"     Business Day: {is_biz}")
        print(f"     Holiday: {is_hol} ({hol_name if hol_name else 'N/A'})")
    
    # Example 3: Add holiday dynamically
    print("\n3. Adding holiday dynamically:")
    
    calendar.add_holiday('2024-07-05', 'Day After Independence Day (Custom)')
    print(f"   Added: 2024-07-05 as custom holiday")
    
    # Check next business days
    print("\n4. Next 5 business days from 2024-07-03:")
    next_days = calendar.next_business_day('2024-07-03', 5)
    for i, d in enumerate(next_days, 1):
        hol_name = calendar.get_holiday_name(d)
        suffix = f" - {hol_name}" if hol_name else ""
        print(f"   Day {i}: {d.strftime('%Y-%m-%d %A')}{suffix}")
    
    # Example 4: Add recurring holiday
    print("\n5. Adding recurring annual holiday:")
    
    # Add same date every year from 2024-2029
    calendar.add_recurring_holiday(
        month=9, 
        day=30, 
        name="Q3 End Holiday", 
        years=range(2024, 2030)
    )
    
    print("   Added: Sep 30 as 'Q3 End Holiday' for 2024-2029")
    print("   Checking 2024-09-30:")
    print(f"     Is holiday? {calendar.is_holiday('2024-09-30')}")
    print(f"     Holiday name: {calendar.get_holiday_name('2024-09-30')}")
    
    # Example 5: Business days between dates
    print("\n6. Business days between dates:")
    start = '2024-01-01'
    end = '2024-01-31'
    biz_count = calendar.business_days_between(start, end)
    print(f"   Business days between {start} and {end}: {biz_count}")
    
    # Example 6: List holidays for a year
    print("\n7. All holidays in 2024:")
    holidays_2024 = calendar.list_holidays(2024)
    for h in holidays_2024:
        name = calendar.get_holiday_name(h)
        print(f"   {h.strftime('%Y-%m-%d %A')}: {name}")

# ========== ULTRA-SIMPLE SOLUTION ==========
def ultra_simple_example():
    """The simplest possible way to add custom holidays"""
    
    from pandas.tseries.offsets import CustomBusinessDay
    
    # Your custom holidays as date strings
    my_holidays = [
        '2024-01-01',  # Already a holiday, but included for clarity
        '2024-03-15',  # Your custom holiday 1
        '2024-06-30',  # Your custom holiday 2
        '2024-10-01',  # Your custom holiday 3
    ]
    
    # Convert to date objects
    holiday_dates = [pd.Timestamp(d).date() for d in my_holidays]
    
    # Create the business day calendar
    custom_bday = CustomBusinessDay(holidays=holiday_dates)
    
    # Use it
    print("\n" + "="*60)
    print("ULTRA-SIMPLE EXAMPLE")
    print("="*60)
    
    start_date = '2024-03-14'
    start = pd.Timestamp(start_date)
    
    print(f"\nNext 10 business days from {start_date} (skipping custom holidays):")
    for i in range(1, 11):
        next_biz = start + (custom_bday * i)
        
        # Check if it's one of our custom holidays
        is_custom_hol = next_biz.date() in holiday_dates
        marker = " [CUSTOM HOLIDAY]" if is_custom_hol else ""
        
        print(f"  Day {i:2}: {next_biz.strftime('%Y-%m-%d %A')}{marker}")

# ========== CORRECTED FLOATING HOLIDAY EXAMPLE ==========
def add_floating_holidays_example():
    """Correct way to add floating holidays"""
    
    def get_nth_weekday(year, month, weekday, n):
        """
        Get the nth weekday of a given month/year
        
        Parameters:
        -----------
        year : int
        month : int
        weekday : int (0=Monday, 6=Sunday)
        n : int (1=first, 2=second, -1=last, etc.)
        
        Returns:
        --------
        datetime.date
        """
        if n > 0:
            # First, second, third occurrence
            first_day = date(year, month, 1)
            # Find first occurrence of the weekday
            days_to_add = (weekday - first_day.weekday()) % 7
            first_occurrence = first_day + timedelta(days=days_to_add)
            return first_occurrence + timedelta(weeks=n-1)
        else:
            # Last occurrence
            # Get first day of next month
            if month == 12:
                next_month = date(year+1, 1, 1)
            else:
                next_month = date(year, month+1, 1)
            
            # Go back to last day of current month
            last_day = next_month - timedelta(days=1)
            
            # Find last occurrence of the weekday
            days_to_subtract = (last_day.weekday() - weekday) % 7
            return last_day - timedelta(days=days_to_subtract)
    
    # Example: Add floating holidays to calendar
    print("\n" + "="*60)
    print("FLOATING HOLIDAYS EXAMPLE")
    print("="*60)
    
    # Create calendar
    calendar = TradingCalendar()
    
    # Add floating holidays for 2024-2026
    for year in range(2024, 2027):
        # Last Friday of June
        last_friday_june = get_nth_weekday(year, 6, 4, -1)  # 4=Friday
        calendar.add_holiday(last_friday_june, f"Summer Break {year}")
        
        # First Monday of September
        first_monday_sep = get_nth_weekday(year, 9, 0, 1)  # 0=Monday
        calendar.add_holiday(first_monday_sep, f"Fall Kickoff {year}")
    
    print("\nFloating holidays added:")
    print(f"  2024 Summer Break: {date(2024, 6, 28)}")
    print(f"  2025 Summer Break: {date(2025, 6, 27)}")
    print(f"  2024 Fall Kickoff: {date(2024, 9, 2)}")

if __name__ == "__main__":
    main()
    ultra_simple_example()
    add_floating_holidays_example()