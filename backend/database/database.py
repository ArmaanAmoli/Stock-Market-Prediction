from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker , declarative_base
from dotenv import load_dotenv
import os
import sys

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if(not DATABASE_URL):
    print("No database url provided")
    sys.exit()

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine) # session maker that will initiate session (temp connection to execute queries)
Base=declarative_base() #Any class that inherits from base becomes a database table.