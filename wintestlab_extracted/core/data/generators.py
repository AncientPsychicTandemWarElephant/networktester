"""
Dynamic test data generators for creating test datasets
"""
import random
import string
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, date, timedelta
import uuid


class DataGenerator:
    """Generates dynamic test data for data-driven testing"""
    
    def __init__(self, seed: Optional[int] = None):
        self.logger = logging.getLogger(__name__)
        if seed is not None:
            random.seed(seed)
            self.logger.info(f"Random seed set to: {seed}")
    
    def generate_users(self, count: int, 
                      include_fields: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Generate user test data
        
        Args:
            count: Number of users to generate
            include_fields: Optional list of fields to include
            
        Returns:
            List of user dictionaries
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        
        self.logger.info(f"Generating {count} user records")
        
        # Default fields
        all_fields = ["name", "email", "age", "active", "role", "created_at"]
        fields = include_fields if include_fields else all_fields
        
        first_names = [
            "John", "Jane", "Bob", "Alice", "Charlie", "Diana", "Eve", "Frank",
            "Grace", "Henry", "Iris", "Jack", "Kate", "Leo", "Mary", "Nick"
        ]
        
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
            "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez"
        ]
        
        roles = ["admin", "user", "moderator", "guest", "editor"]
        domains = ["example.com", "test.org", "demo.net", "sample.io"]
        
        users = []
        
        for i in range(count):
            user = {}
            
            if "name" in fields:
                first = random.choice(first_names)
                last = random.choice(last_names)
                user["name"] = f"{first} {last}"
            
            if "email" in fields:
                if "name" in user:
                    # Generate email based on name
                    name_parts = user["name"].lower().split()
                    email_name = f"{name_parts[0]}.{name_parts[1]}"
                else:
                    email_name = f"user{i+1}"
                
                domain = random.choice(domains)
                user["email"] = f"{email_name}@{domain}"
            
            if "age" in fields:
                user["age"] = random.randint(18, 75)
            
            if "active" in fields:
                user["active"] = random.choice([True, True, True, False])  # 75% active
            
            if "role" in fields:
                user["role"] = random.choice(roles)
            
            if "created_at" in fields:
                # Random date in the last 2 years
                days_ago = random.randint(0, 730)
                created_date = datetime.now() - timedelta(days=days_ago)
                user["created_at"] = created_date.isoformat()
            
            users.append(user)
        
        self.logger.info(f"Generated {len(users)} user records")
        return users
    
    def generate_sequence(self, start: int = 1, count: int = 10, 
                         step: int = 1, format_string: Optional[str] = None) -> List[Any]:
        """
        Generate sequence data (numbers, formatted strings, etc.)
        
        Args:
            start: Starting value
            count: Number of items to generate
            step: Step between values
            format_string: Optional format string (e.g., "ID_{:03d}")
            
        Returns:
            List of sequence values
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        
        self.logger.info(f"Generating sequence: start={start}, count={count}, step={step}")
        
        sequence = []
        current = start
        
        for _ in range(count):
            if format_string:
                sequence.append(format_string.format(current))
            else:
                sequence.append(current)
            
            current += step
        
        return sequence
    
    def generate_random_strings(self, count: int, length: int = 10,
                               charset: str = None, prefix: str = "",
                               suffix: str = "") -> List[str]:
        """
        Generate random strings
        
        Args:
            count: Number of strings to generate
            length: Length of each string (excluding prefix/suffix)
            charset: Character set to use (default: alphanumeric)
            prefix: Optional prefix for each string
            suffix: Optional suffix for each string
            
        Returns:
            List of random strings
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        if length <= 0:
            raise ValueError("Length must be positive")
        
        if charset is None:
            charset = string.ascii_letters + string.digits
        
        self.logger.info(f"Generating {count} random strings of length {length}")
        
        strings = []
        
        for _ in range(count):
            random_part = ''.join(random.choices(charset, k=length))
            full_string = f"{prefix}{random_part}{suffix}"
            strings.append(full_string)
        
        return strings
    
    def generate_date_range(self, start_date: date, end_date: date,
                           format_string: str = "%Y-%m-%d") -> List[str]:
        """
        Generate date range
        
        Args:
            start_date: Starting date
            end_date: Ending date (inclusive)
            format_string: Date format string
            
        Returns:
            List of formatted date strings
        """
        if start_date > end_date:
            raise ValueError("Start date must be before or equal to end date")
        
        self.logger.info(f"Generating date range: {start_date} to {end_date}")
        
        dates = []
        current_date = start_date
        
        while current_date <= end_date:
            dates.append(current_date.strftime(format_string))
            current_date += timedelta(days=1)
        
        return dates
    
    def generate_product_data(self, count: int) -> List[Dict[str, Any]]:
        """
        Generate product test data
        
        Args:
            count: Number of products to generate
            
        Returns:
            List of product dictionaries
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        
        self.logger.info(f"Generating {count} product records")
        
        categories = ["Electronics", "Clothing", "Books", "Home", "Sports", "Beauty"]
        adjectives = ["Premium", "Deluxe", "Standard", "Basic", "Pro", "Ultimate"]
        nouns = ["Widget", "Device", "Tool", "Kit", "Set", "System", "Solution"]
        
        products = []
        
        for i in range(count):
            category = random.choice(categories)
            adjective = random.choice(adjectives)
            noun = random.choice(nouns)
            
            product = {
                "id": f"PROD_{i+1:04d}",
                "name": f"{adjective} {noun}",
                "category": category,
                "price": round(random.uniform(9.99, 999.99), 2),
                "in_stock": random.choice([True, True, False]),  # 67% in stock
                "rating": round(random.uniform(1.0, 5.0), 1),
                "reviews_count": random.randint(0, 1000)
            }
            
            products.append(product)
        
        return products
    
    def generate_test_cases(self, count: int, 
                           test_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        Generate test case data
        
        Args:
            count: Number of test cases to generate
            test_types: List of test types to choose from
            
        Returns:
            List of test case dictionaries
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        
        if test_types is None:
            test_types = ["smoke", "regression", "integration", "unit", "e2e"]
        
        self.logger.info(f"Generating {count} test case records")
        
        priorities = ["high", "medium", "low"]
        statuses = ["pass", "fail", "skip", "pending"]
        
        test_cases = []
        
        for i in range(count):
            test_case = {
                "id": f"TEST_{i+1:04d}",
                "name": f"Test Case {i+1}",
                "type": random.choice(test_types),
                "priority": random.choice(priorities),
                "status": random.choice(statuses),
                "duration": random.randint(1, 300),  # seconds
                "browser": random.choice(["chrome", "firefox", "safari", "edge"]),
                "environment": random.choice(["dev", "staging", "prod"]),
                "created_by": f"user{random.randint(1, 10)}"
            }
            
            test_cases.append(test_case)
        
        return test_cases
    
    def generate_login_combinations(self, 
                                  valid_users: List[str],
                                  invalid_users: List[str] = None,
                                  valid_passwords: List[str] = None,
                                  invalid_passwords: List[str] = None) -> List[Dict[str, Any]]:
        """
        Generate login test combinations
        
        Args:
            valid_users: List of valid usernames
            invalid_users: List of invalid usernames
            valid_passwords: List of valid passwords
            invalid_passwords: List of invalid passwords
            
        Returns:
            List of login test combinations
        """
        if not valid_users:
            raise ValueError("At least one valid user is required")
        
        if valid_passwords is None:
            valid_passwords = ["password123", "secret456", "admin"]
        
        if invalid_users is None:
            invalid_users = ["nonexistent", "deleted_user", ""]
        
        if invalid_passwords is None:
            invalid_passwords = ["wrong", "123456", "", "invalid"]
        
        self.logger.info("Generating login test combinations")
        
        combinations = []
        
        # Valid combinations
        for user in valid_users:
            for password in valid_passwords:
                combinations.append({
                    "username": user,
                    "password": password,
                    "expected_result": "success",
                    "test_type": "valid_login"
                })
        
        # Invalid user, valid password
        for user in invalid_users:
            password = random.choice(valid_passwords)
            combinations.append({
                "username": user,
                "password": password,
                "expected_result": "failure",
                "test_type": "invalid_user"
            })
        
        # Valid user, invalid password
        for password in invalid_passwords:
            user = random.choice(valid_users)
            combinations.append({
                "username": user,
                "password": password,
                "expected_result": "failure",
                "test_type": "invalid_password"
            })
        
        # Invalid user, invalid password
        for _ in range(3):  # Just a few combinations
            user = random.choice(invalid_users)
            password = random.choice(invalid_passwords)
            combinations.append({
                "username": user,
                "password": password,
                "expected_result": "failure",
                "test_type": "invalid_both"
            })
        
        # Shuffle combinations
        random.shuffle(combinations)
        
        self.logger.info(f"Generated {len(combinations)} login combinations")
        return combinations
    
    def generate_boundary_values(self, data_type: str, **kwargs) -> List[Any]:
        """
        Generate boundary value test data
        
        Args:
            data_type: Type of boundary values ("int", "string", "date")
            **kwargs: Additional parameters specific to data type
            
        Returns:
            List of boundary values
        """
        self.logger.info(f"Generating boundary values for type: {data_type}")
        
        if data_type == "int":
            min_val = kwargs.get("min", 0)
            max_val = kwargs.get("max", 100)
            
            return [
                min_val - 1,    # Below minimum
                min_val,        # Minimum
                min_val + 1,    # Above minimum
                max_val - 1,    # Below maximum
                max_val,        # Maximum
                max_val + 1,    # Above maximum
            ]
        
        elif data_type == "string":
            min_length = kwargs.get("min_length", 0)
            max_length = kwargs.get("max_length", 10)
            
            values = []
            
            if min_length > 0:
                values.append("a" * (min_length - 1))  # Below minimum
            
            values.extend([
                "a" * min_length,       # Minimum length
                "a" * (min_length + 1), # Above minimum
                "a" * (max_length - 1), # Below maximum
                "a" * max_length,       # Maximum length
                "a" * (max_length + 1), # Above maximum
            ])
            
            return values
        
        elif data_type == "date":
            start_date = kwargs.get("start_date", date(2024, 1, 1))
            end_date = kwargs.get("end_date", date(2024, 12, 31))
            
            return [
                (start_date - timedelta(days=1)).strftime("%Y-%m-%d"),  # Before range
                start_date.strftime("%Y-%m-%d"),                        # Start of range
                (start_date + timedelta(days=1)).strftime("%Y-%m-%d"),  # After start
                (end_date - timedelta(days=1)).strftime("%Y-%m-%d"),    # Before end
                end_date.strftime("%Y-%m-%d"),                          # End of range
                (end_date + timedelta(days=1)).strftime("%Y-%m-%d"),    # After range
            ]
        
        else:
            raise ValueError(f"Unsupported data type: {data_type}")
    
    def generate_uuid_list(self, count: int, prefix: str = "", 
                          format_type: str = "uuid4") -> List[str]:
        """
        Generate list of UUIDs
        
        Args:
            count: Number of UUIDs to generate
            prefix: Optional prefix for each UUID
            format_type: UUID format ("uuid4", "uuid1")
            
        Returns:
            List of UUID strings
        """
        if count <= 0:
            raise ValueError("Count must be positive")
        
        self.logger.info(f"Generating {count} UUIDs")
        
        uuids = []
        
        for _ in range(count):
            if format_type == "uuid1":
                new_uuid = uuid.uuid1()
            else:  # Default to uuid4
                new_uuid = uuid.uuid4()
            
            uuid_string = f"{prefix}{str(new_uuid)}" if prefix else str(new_uuid)
            uuids.append(uuid_string)
        
        return uuids