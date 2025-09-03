#!/usr/bin/env python3
"""
Comprehensive database fix script
This script will fix all database schema issues
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import engine
from app.models import Base

def fix_database_schema():
    """Fix all database schema issues"""
    try:
        with engine.connect() as connection:
            print("🔧 Checking and fixing database schema...")
            
            # 1. Add client_id column to documents table if it doesn't exist
            result = connection.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'documents' AND column_name = 'client_id'
            """))
            
            if not result.fetchone():
                print("✅ Adding client_id column to documents table...")
                connection.execute(text("""
                    ALTER TABLE documents 
                    ADD COLUMN client_id INTEGER REFERENCES clients(client_id)
                """))
                print("✅ client_id column added successfully!")
            else:
                print("✅ client_id column already exists in documents table")
            
            # 2. Ensure all required tables exist
            tables_to_check = [
                'users', 'lawyers', 'clients', 'cases', 'appointments', 
                'documents', 'case_activities', 'team_members', 'tasks', 
                'invoices', 'invoice_items', 'chat_sessions', 'chat_messages'
            ]
            
            for table in tables_to_check:
                result = connection.execute(text(f"""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = '{table}'
                    )
                """))
                
                if result.scalar():
                    print(f"✅ Table '{table}' exists")
                else:
                    print(f"❌ Table '{table}' does not exist - creating...")
                    # This will be handled by SQLAlchemy model creation
            
            # 3. Create all tables if they don't exist
            print("🔧 Creating all tables...")
            Base.metadata.create_all(bind=engine)
            print("✅ All tables created successfully!")
            
            # 4. Check if we have any data
            result = connection.execute(text("SELECT COUNT(*) FROM users"))
            user_count = result.scalar()
            print(f"📊 Found {user_count} users in database")
            
            result = connection.execute(text("SELECT COUNT(*) FROM clients"))
            client_count = result.scalar()
            print(f"📊 Found {client_count} clients in database")
            
            result = connection.execute(text("SELECT COUNT(*) FROM cases"))
            case_count = result.scalar()
            print(f"📊 Found {case_count} cases in database")
            
            connection.commit()
            print("✅ Database schema fix completed successfully!")
            return True
                
    except Exception as e:
        print(f"❌ Error fixing database schema: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting database schema fix...")
    success = fix_database_schema()
    if success:
        print("✅ Database is now ready!")
    else:
        print("❌ Failed to fix database schema")
        sys.exit(1) 