from sqlalchemy import Column , Integer , String , Float , Date , ForeignKey , UniqueConstraint
from sqlalchemy.orm import relationship
from database import Base

class OHCLVRaw(Base):
    '''
        Consist of raw 1-day stocks data from yfinance
        OPEN - Opening price of a particular day (price at 9:15 AM)
        HIGH - Highest price throughout a particular day
        LOW - Lowest price throughout a particular day
        CLOSE - Closing price of a particular day (price at 3:40 to 4:00 PM)
        VOLMUE - The total number of shares traded
    '''
    
    __tablename__ = "ohclv_raw"
    
    id = Column(Integer , primary_key=True)
    symbol = Column(String , nullable=False)
    date = Column(Date , nullable=False)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Integer)
    
    __table_args__=(
        UniqueConstraint("symbol" , "date" , name="uq_symbol_date"),
    ) # this prevents from inserting duplicate price of a share at a particular day.