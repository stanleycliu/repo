from datetime import datetime, timedelta, date
import pandas as pd
from pandas.tseries.offsets import BDay, CustomBusinessDay
from pandas.tseries.holiday import USFederalHolidayCalendar
import holidays

class BusinessDayCalculator:
    def __init__(self, country='US', include_holidays=True):
        """
        Initialize business day calculator
        
        Parameters:
        -----------
        country : str
            Country code for holidays ('US' for United States)
        include_holidays : bool
            Whether to consider holidays
        """
        self.country = country
        self.include_holidays = include_holidays
        
        if include_holidays and country == 'US':
            self.calendar = USFederalHolidayCalendar()
            self.bday_offset = CustomBusinessDay(calendar=self.calendar)
            # Also create holidays object for manual checks
            self.holidays_obj = holidays.US(years=range(2000, 2030))
        else:
            self.calendar = None
            self.bday_offset = BDay()  # Weekends only
            self.holidays_obj = None
    
    def is_business_day(self, check_date):
        """
        Check if a date is a business day
        
        Parameters:
        -----------
        check_date : datetime, date, or str
            Date to check
        
        Returns:
        --------
        bool
        """
        # Convert to pandas Timestamp
        if isinstance(check_date, str):
            dt = pd.Timestamp(check_date)
        elif isinstance(check_date, (datetime, date)):
            dt = pd.Timestamp(check_date)
        else:
            dt = check_date
        
        # Check if weekend
        if dt.weekday() >= 5:  # Monday=0, Sunday=6
            return False
        
        # Check if holiday (if enabled)
        if self.include_holidays and self.holidays_obj:
            date_date = dt.date() if hasattr(dt, 'date') else dt
            if date_date in self.holidays_obj:
                return False
        
        return True
    
    def next_business_day(self, start_date, n=1):
        """
        Get the next business day(s)
        
        Parameters:
        -----------
        start_date : datetime, date, or str
            Starting date
        n : int
            Number of business days to add
        
        Returns:
        --------
        datetime or list of datetimes
        """
        # Convert to pandas Timestamp
        if isinstance(start_date, str):
            start_dt = pd.Timestamp(start_date)
        elif isinstance(start_date, (datetime, date)):
            start_dt = pd.Timestamp(start_date)
        else:
            start_dt = start_date
        
        # Use pandas offset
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
    
    def add_business_days(self, start_date, n):
        """Alias for next_business_day for multiple days"""
        return self.next_business_day(start_date, n)
    
    def get_next_n_business_days(self, start_date, n):
        """
        Get list of next n business days
        
        Parameters:
        -----------
        start_date : datetime, date, or str
            Starting date
        n : int
            Number of business days
        
        Returns:
        --------
        list of datetimes
        """
        # Start from next business day after start_date
        start_from = self.next_business_day(start_date, 1)
        
        # Get n-1 more business days
        result = [start_from]
        current = pd.Timestamp(start_from)
        
        for _ in range(n - 1):
            current += self.bday_offset
            result.append(current.to_pydatetime())
        
        return result
    
    def business_days_between(self, start_date, end_date):
        """
        Count business days between two dates
        
        Parameters:
        -----------
        start_date : datetime, date, or str
            Start date
        end_date : datetime, date, or str
            End date
        
        Returns:
        --------
        int
        """
        # Convert to pandas Timestamps
        if isinstance(start_date, str):
            start_dt = pd.Timestamp(start_date)
        elif isinstance(start_date, (datetime, date)):
            start_dt = pd.Timestamp(start_date)
        else:
            start_dt = start_date
        
        if isinstance(end_date, str):
            end_dt = pd.Timestamp(end_date)
        elif isinstance(end_date, (datetime, date)):
            end_dt = pd.Timestamp(end_date)
        else:
            end_dt = end_date
        
        # Generate date range and count business days
        dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
        count = sum(1 for d in dates if self.is_business_day(d))
        
        return count

# Alternative simplified version
class SimpleBusinessDayCalculator:
    """Simplified version with just the essential methods"""
    
    @staticmethod
    def next_business_day(start_date, include_holidays=True):
        """
        Get next business day
        
        Parameters:
        -----------
        start_date : datetime, date, or str
            Starting date
        include_holidays : bool
            Whether to consider US holidays
        
        Returns:
        --------
        datetime
        """
        if include_holidays:
            cal = USFederalHolidayCalendar()
            bday = CustomBusinessDay(calendar=cal)
        else:
            bday = BDay()
        
        if isinstance(start_date, str):
            start_dt = pd.Timestamp(start_date)
        else:
            start_dt = pd.Timestamp(start_date)
        
        next_dt = start_dt + bday
        return next_dt.to_pydatetime()
    
    @staticmethod
    def next_n_business_days(start_date, n, include_holidays=True):
        """
        Get next n business days
        
        Parameters:
        -----------
        start_date : datetime, date, or str
            Starting date
        n : int
            Number of business days
        include_holidays : bool
            Whether to consider US holidays
        
        Returns:
        --------
        list of datetimes
        """
        if include_holidays:
            cal = USFederalHolidayCalendar()
            bday = CustomBusinessDay(calendar=cal)
        else:
            bday = BDay()
        
        if isinstance(start_date, str):
            start_dt = pd.Timestamp(start_date)
        else:
            start_dt = pd.Timestamp(start_date)
        
        dates = []
        current = start_dt
        
        for _ in range(n):
            current += bday
            dates.append(current.to_pydatetime())
        
        return dates

# Function-based approach (easiest)
def get_next_business_day(start_date, include_holidays=True):
    """
    Simple function to get next business day
    
    Parameters:
    -----------
    start_date : datetime, date, or str
        Starting date
    include_holidays : bool
        Whether to consider US holidays
    
    Returns:
    --------
    datetime
    """
    if include_holidays:
        cal = USFederalHolidayCalendar()
        bday = CustomBusinessDay(calendar=cal)
    else:
        bday = BDay()
    
    start_dt = pd.Timestamp(start_date)
    next_dt = start_dt + bday
    return next_dt.to_pydatetime()

def get_next_n_business_days(start_date, n, include_holidays=True):
    """
    Simple function to get next n business days
    
    Parameters:
    -----------
    start_date : datetime, date, or str
        Starting date
    n : int
        Number of business days
    include_holidays : bool
        Whether to consider US holidays
    
    Returns:
    --------
    list of datetimes
    """
    if include_holidays:
        cal = USFederalHolidayCalendar()
        bday = CustomBusinessDay(calendar=cal)
    else:
        bday = BDay()
    
    start_dt = pd.Timestamp(start_date)
    dates = []
    current = start_dt
    
    for _ in range(n):
        current += bday
        dates.append(current.to_pydatetime())
    
    return dates

# Example usage
if __name__ == "__main__":
    print("=" * 60)
    print("BUSINESS DAY CALCULATOR")
    print("=" * 60)
    
    # Test date (New Year's Day - holiday)
    test_date = datetime(2025, 12, 31)
    
    # Method 1: Using the class
    print("\n1. Using BusinessDayCalculator class:")
    calc = BusinessDayCalculator(country='US', include_holidays=True)
    
    # Check if business day
    is_biz = calc.is_business_day(test_date)
    print(f"   Is {test_date.strftime('%Y-%m-%d')} a business day? {is_biz}")
    
    # Get next business day
    next_biz = calc.next_business_day(test_date)
    print(f"   Next business day: {next_biz.strftime('%Y-%m-%d %A')}")
    
    # Get next 5 business days
    next_5_biz = calc.get_next_n_business_days(test_date, 5)
    print(f"   Next 5 business days:")
    for i, d in enumerate(next_5_biz, 1):
        print(f"     Day {i}: {d.strftime('%Y-%m-%d %A')}")
    
    # Method 2: Using simple static methods
    print("\n2. Using SimpleBusinessDayCalculator:")
    next_biz_simple = SimpleBusinessDayCalculator.next_business_day(test_date)
    print(f"   Next business day: {next_biz_simple.strftime('%Y-%m-%d %A')}")
    
    # Method 3: Using simple functions
    print("\n3. Using simple functions:")
    next_biz_func = get_next_business_day(test_date)
    print(f"   Next business day: {next_biz_func.strftime('%Y-%m-%d %A')}")
    
    next_5_func = get_next_n_business_days(test_date, 5)
    print(f"   Next 5 business days:")
    for i, d in enumerate(next_5_func, 1):
        print(f"     Day {i}: {d.strftime('%Y-%m-%d %A')}")
    
    # Test without holidays
    print("\n4. Without holidays (weekends only):")
    next_biz_no_hol = get_next_business_day(test_date, include_holidays=False)
    print(f"   Next business day (no holidays): {next_biz_no_hol.strftime('%Y-%m-%d %A')}")
    
    # Test different date formats
    print("\n5. Testing different date formats:")
    
    # String format
    next_from_str = get_next_business_day("2024-01-01")
    print(f"   From string '2024-01-01': {next_from_str.strftime('%Y-%m-%d %A')}")
    
    # Date object
    date_obj = date(2024, 1, 1)
    next_from_date = get_next_business_day(date_obj)
    print(f"   From date object: {next_from_date.strftime('%Y-%m-%d %A')}")
    
    # pandas Timestamp
    ts = pd.Timestamp("2024-01-01")
    next_from_ts = get_next_business_day(ts)
    print(f"   From pandas Timestamp: {next_from_ts.strftime('%Y-%m-%d %A')}")
    
    # Test business days between
    print("\n6. Business days between dates:")
    calc = BusinessDayCalculator()
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 31)
    biz_days_count = calc.business_days_between(start, end)
    print(f"   Business days between {start.strftime('%Y-%m-%d')} and {end.strftime('%Y-%m-%d')}: {biz_days_count}")