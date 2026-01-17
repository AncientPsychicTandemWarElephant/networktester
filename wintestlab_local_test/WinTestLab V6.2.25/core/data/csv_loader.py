"""
CSV data loading and processing for data-driven testing
"""
import csv
import logging
from typing import List, Dict, Any, Optional, Callable, Union
from pathlib import Path


class CSVLoader:
    """Handles CSV file loading and processing for test data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def load_csv(self, file_path: Union[str, Path], 
                 encoding: str = 'utf-8',
                 delimiter: str = ',',
                 row_filter: Optional[Callable[[Dict[str, str]], bool]] = None) -> List[Dict[str, str]]:
        """
        Load CSV file and return list of dictionaries
        
        Args:
            file_path: Path to CSV file
            encoding: File encoding (default: utf-8)
            delimiter: CSV delimiter (default: comma)
            row_filter: Optional function to filter rows
            
        Returns:
            List of dictionaries, one per CSV row
            
        Raises:
            FileNotFoundError: If CSV file doesn't exist
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        self.logger.info(f"Loading CSV file: {file_path}")
        
        try:
            data = []
            
            with open(file_path, 'r', encoding=encoding, newline='') as csvfile:
                reader = csv.DictReader(csvfile, delimiter=delimiter)
                
                for row_num, row in enumerate(reader, start=1):
                    # Apply row filter if provided
                    if row_filter is None or row_filter(row):
                        # Clean up row data (strip whitespace)
                        cleaned_row = {k.strip(): v.strip() for k, v in row.items()}
                        data.append(cleaned_row)
                    else:
                        self.logger.debug(f"Filtered out row {row_num}")
            
            self.logger.info(f"Loaded {len(data)} rows from CSV file")
            return data
            
        except Exception as e:
            self.logger.error(f"Failed to load CSV file: {e}")
            raise
    
    def load_csv_with_types(self, file_path: Union[str, Path],
                           type_mapping: Dict[str, type],
                           encoding: str = 'utf-8',
                           delimiter: str = ',') -> List[Dict[str, Any]]:
        """
        Load CSV file with automatic type conversion
        
        Args:
            file_path: Path to CSV file
            type_mapping: Dictionary mapping column names to Python types
            encoding: File encoding
            delimiter: CSV delimiter
            
        Returns:
            List of dictionaries with typed values
        """
        file_path = Path(file_path)
        
        self.logger.info(f"Loading CSV with type conversion: {file_path}")
        
        try:
            raw_data = self.load_csv(file_path, encoding, delimiter)
            typed_data = []
            
            for row_num, row in enumerate(raw_data, start=1):
                typed_row = {}
                
                for column, value in row.items():
                    if column in type_mapping:
                        try:
                            # Convert to specified type
                            target_type = type_mapping[column]
                            
                            if target_type == bool:
                                # Special handling for boolean values
                                typed_row[column] = value.lower() in ('true', '1', 'yes', 'on')
                            elif target_type == int:
                                typed_row[column] = int(float(value)) if value else 0
                            elif target_type == float:
                                typed_row[column] = float(value) if value else 0.0
                            else:
                                typed_row[column] = target_type(value) if value else None
                                
                        except (ValueError, TypeError) as e:
                            self.logger.warning(f"Type conversion failed for row {row_num}, column '{column}': {e}")
                            typed_row[column] = value  # Keep as string
                    else:
                        # No type specified, keep as string
                        typed_row[column] = value
                
                typed_data.append(typed_row)
            
            self.logger.info(f"Applied type conversions to {len(typed_data)} rows")
            return typed_data
            
        except Exception as e:
            self.logger.error(f"Failed to load CSV with types: {e}")
            raise
    
    def save_csv(self, data: List[Dict[str, Any]], file_path: Union[str, Path],
                 encoding: str = 'utf-8', delimiter: str = ',') -> None:
        """
        Save data to CSV file
        
        Args:
            data: List of dictionaries to save
            file_path: Path for output CSV file
            encoding: File encoding
            delimiter: CSV delimiter
        """
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not data:
            self.logger.warning("No data to save to CSV")
            return
        
        self.logger.info(f"Saving {len(data)} rows to CSV: {file_path}")
        
        try:
            # Get fieldnames from first row
            fieldnames = list(data[0].keys())
            
            with open(file_path, 'w', encoding=encoding, newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=delimiter)
                writer.writeheader()
                writer.writerows(data)
            
            self.logger.info("CSV file saved successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to save CSV file: {e}")
            raise
    
    def filter_csv_data(self, data: List[Dict[str, Any]], 
                       filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Filter CSV data based on column values
        
        Args:
            data: List of dictionaries to filter
            filters: Dictionary of column_name: expected_value pairs
            
        Returns:
            Filtered list of dictionaries
        """
        self.logger.info(f"Applying filters to {len(data)} rows: {filters}")
        
        filtered_data = []
        
        for row in data:
            matches_all = True
            
            for column, expected_value in filters.items():
                if column not in row:
                    self.logger.warning(f"Filter column '{column}' not found in data")
                    matches_all = False
                    break
                
                row_value = row[column]
                
                # Handle different comparison types
                if isinstance(expected_value, str) and expected_value.startswith('*'):
                    # Wildcard matching
                    pattern = expected_value[1:]  # Remove *
                    if pattern not in str(row_value):
                        matches_all = False
                        break
                elif isinstance(expected_value, (list, tuple)):
                    # Value must be in list
                    if row_value not in expected_value:
                        matches_all = False
                        break
                else:
                    # Exact match
                    if str(row_value) != str(expected_value):
                        matches_all = False
                        break
            
            if matches_all:
                filtered_data.append(row)
        
        self.logger.info(f"Filter result: {len(filtered_data)} rows match criteria")
        return filtered_data
    
    def group_csv_data(self, data: List[Dict[str, Any]], 
                      group_by: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group CSV data by a column value
        
        Args:
            data: List of dictionaries to group
            group_by: Column name to group by
            
        Returns:
            Dictionary mapping group values to lists of rows
        """
        if not data:
            return {}
        
        if group_by not in data[0]:
            raise ValueError(f"Group column '{group_by}' not found in data")
        
        self.logger.info(f"Grouping {len(data)} rows by column: {group_by}")
        
        groups = {}
        
        for row in data:
            group_value = str(row[group_by])
            
            if group_value not in groups:
                groups[group_value] = []
            
            groups[group_value].append(row)
        
        self.logger.info(f"Created {len(groups)} groups")
        return groups
    
    def merge_csv_files(self, file_paths: List[Union[str, Path]], 
                       output_path: Union[str, Path],
                       encoding: str = 'utf-8') -> None:
        """
        Merge multiple CSV files into one
        
        Args:
            file_paths: List of CSV file paths to merge
            output_path: Path for merged output file
            encoding: File encoding
        """
        self.logger.info(f"Merging {len(file_paths)} CSV files")
        
        all_data = []
        all_columns = set()
        
        # Load all CSV files
        for file_path in file_paths:
            try:
                data = self.load_csv(file_path, encoding=encoding)
                all_data.extend(data)
                
                # Collect all unique columns
                if data:
                    all_columns.update(data[0].keys())
                    
            except Exception as e:
                self.logger.error(f"Failed to load {file_path} for merging: {e}")
                raise
        
        # Ensure all rows have all columns
        normalized_data = []
        for row in all_data:
            normalized_row = {col: row.get(col, '') for col in all_columns}
            normalized_data.append(normalized_row)
        
        # Save merged data
        self.save_csv(normalized_data, output_path, encoding=encoding)
        
        self.logger.info(f"Merged {len(all_data)} total rows into {output_path}")
    
    def validate_csv_structure(self, file_path: Union[str, Path],
                              required_columns: List[str],
                              encoding: str = 'utf-8') -> Dict[str, Any]:
        """
        Validate CSV file structure
        
        Args:
            file_path: Path to CSV file
            required_columns: List of column names that must be present
            encoding: File encoding
            
        Returns:
            Validation result dictionary
        """
        file_path = Path(file_path)
        
        self.logger.info(f"Validating CSV structure: {file_path}")
        
        try:
            # Load just the first row to check structure
            with open(file_path, 'r', encoding=encoding) as csvfile:
                reader = csv.DictReader(csvfile)
                first_row = next(reader, None)
                
                if first_row is None:
                    return {
                        "valid": False,
                        "error": "Empty CSV file",
                        "missing_columns": required_columns,
                        "extra_columns": [],
                        "total_columns": 0
                    }
                
                actual_columns = set(first_row.keys())
                required_columns_set = set(required_columns)
                
                missing_columns = list(required_columns_set - actual_columns)
                extra_columns = list(actual_columns - required_columns_set)
                
                is_valid = len(missing_columns) == 0
                
                result = {
                    "valid": is_valid,
                    "missing_columns": missing_columns,
                    "extra_columns": extra_columns,
                    "total_columns": len(actual_columns),
                    "actual_columns": list(actual_columns)
                }
                
                if not is_valid:
                    result["error"] = f"Missing required columns: {missing_columns}"
                
                self.logger.info(f"CSV validation result: valid={is_valid}")
                return result
                
        except Exception as e:
            self.logger.error(f"CSV validation failed: {e}")
            return {
                "valid": False,
                "error": str(e),
                "missing_columns": required_columns,
                "extra_columns": [],
                "total_columns": 0
            }