#!/usr/bin/env python3
"""
Script to make lawyer_id column nullable in clients table
This fixes the signup issue where clients can't be created without a lawyer
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import engine

def fix_client_lawyer_nullable():
    """Make lawyer_id column nullable in clients table"""
    try:
        with engine.connect() as connection:
            print("🔧 Making lawyer_id column nullable in clients table...")
            
            # Check if the column is currently NOT NULL
            result = connection.execute(text("""
                SELECT is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'clients' AND column_name = 'lawyer_id'
            """))
            
            column_info = result.fetchone()
            if column_info and column_info[0] == 'NO':
                print("✅ Making lawyer_id column nullable...")
                connection.execute(text("""
                    ALTER TABLE clients 
                    ALTER COLUMN lawyer_id DROP NOT NULL
                """))
                print("✅ lawyer_id column is now nullable!")
            else:
                print("✅ lawyer_id column is already nullable")
            
            connection.commit()
            print("✅ Database schema updated successfully!")
            return True
                
    except Exception as e:
        print(f"❌ Error updating database schema: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting client-lawyer relationship fix...")
    success = fix_client_lawyer_nullable()
    if success:
        print("✅ Client signup should now work properly!")
    else:
        print("❌ Failed to update database schema")
        sys.exit(1) 