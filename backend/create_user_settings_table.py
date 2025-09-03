#!/usr/bin/env python3
"""
Script to create the user_settings table in the database.
Run this script to add the user_settings table for storing user preferences.
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Add the parent directory to the path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db
from app.models import Base, UserSettings

# Load environment variables
load_dotenv()

def create_user_settings_table():
    """Create the user_settings table in the database"""
    
    # Get database URL from environment
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/legal_mentor")
    
    try:
        # Create engine
        engine = create_engine(database_url)
        
        # Create all tables (this will create the user_settings table)
        Base.metadata.create_all(bind=engine)
        
        print("✅ User settings table created successfully!")
        
        # Verify the table exists
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'user_settings'
            """))
            
            if result.fetchone():
                print("✅ user_settings table verified in database")
            else:
                print("❌ user_settings table not found in database")
                
    except Exception as e:
        print(f"❌ Error creating user_settings table: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🔄 Creating user_settings table...")
    success = create_user_settings_table()
    
    if success:
        print("🎉 User settings table setup completed successfully!")
    else:
        print("💥 Failed to create user settings table")
        sys.exit(1) 