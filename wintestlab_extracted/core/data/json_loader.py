"""
JSON data loading and processing for data-driven testing
"""
import json
import logging
from typing import Any, Dict, List, Union, Optional
from pathlib import Path


class JSONLoader:
    """Handles JSON file loading and processing for test data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def load_json(self, file_path: Union[str, Path], 
                  encoding: str = 'utf-8',
                  path: Optional[str] = None) -> Any:
        """
        Load JSON file and optionally extract specific path
        
        Args:
            file_path: Path to JSON file
            encoding: File encoding (default: utf-8)
            path: Optional dot notation path to extract (e.g., "data.items")
            
        Returns:
            JSON data or extracted path value
            
        Raises:
            FileNotFoundError: If JSON file doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"JSON file not found: {file_path}")
        
        self.logger.info(f"Loading JSON file: {file_path}")
        
        try:
            with open(file_path, 'r', encoding=encoding) as jsonfile:
                data = json.load(jsonfile)
            
            if path:
                data = self.extract_json_path(data, path)
                self.logger.info(f"Extracted path '{path}' from JSON")
            
            self.logger.info("JSON file loaded successfully")
            return data
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON format: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to load JSON file: {e}")
            raise
    
    def save_json(self, data: Any, file_path: Union[str, Path],
                  encoding: str = 'utf-8', indent: int = 2) -> None:
        """
        Save data to JSON file
        
        Args:
            data: Data to save as JSON
            file_path: Path for output JSON file
            encoding: File encoding
            indent: JSON indentation (None for compact format)
        """
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Saving data to JSON file: {file_path}")
        
        try:
            with open(file_path, 'w', encoding=encoding) as jsonfile:
                json.dump(data, jsonfile, indent=indent, ensure_ascii=False)
            
            self.logger.info("JSON file saved successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to save JSON file: {e}")
            raise
    
    def extract_json_path(self, data: Any, path: str) -> Any:
        """
        Extract value from JSON data using dot notation path
        
        Args:
            data: JSON data
            path: Dot notation path (e.g., "response.data.items[0].name")
            
        Returns:
            Extracted value
            
        Raises:
            ValueError: If path is invalid
        """
        if not path:
            return data
        
        self.logger.debug(f"Extracting JSON path: {path}")
        
        try:
            keys = path.split('.')
            current = data
            
            for key in keys:
                # Handle array indices
                if '[' in key and ']' in key:
                    # Extract array key and index
                    array_key = key[:key.index('[')]
                    index_part = key[key.index('['):key.index(']')+1]
                    
                    # Move to array
                    if array_key:
                        current = current[array_key]
                    
                    # Handle multiple indices like [0][1]
                    while '[' in index_part:
                        start_idx = index_part.index('[')
                        end_idx = index_part.index(']')
                        index_str = index_part[start_idx+1:end_idx]
                        
                        try:
                            index = int(index_str)
                            current = current[index]
                        except (ValueError, TypeError):
                            # Handle string keys in arrays/objects
                            current = current[index_str]
                        
                        index_part = index_part[end_idx+1:]
                else:
                    # Regular object key
                    current = current[key]
            
            return current
            
        except (KeyError, IndexError, TypeError, AttributeError) as e:
            error_msg = f"Invalid JSON path '{path}': {e}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
    
    def load_json_array_as_records(self, file_path: Union[str, Path],
                                  encoding: str = 'utf-8') -> List[Dict[str, Any]]:
        """
        Load JSON array and ensure it returns list of records
        
        Args:
            file_path: Path to JSON file
            encoding: File encoding
            
        Returns:
            List of dictionaries (records)
        """
        data = self.load_json(file_path, encoding)
        
        if isinstance(data, list):
            # Already a list
            self.logger.info(f"Loaded {len(data)} records from JSON array")
            return data
        elif isinstance(data, dict):
            # Convert single object to single-item list
            self.logger.info("Converted single JSON object to record list")
            return [data]
        else:
            # Wrap primitive value in record
            self.logger.info("Wrapped primitive value in record")
            return [{"value": data}]
    
    def merge_json_files(self, file_paths: List[Union[str, Path]],
                        output_path: Union[str, Path],
                        merge_strategy: str = "array") -> None:
        """
        Merge multiple JSON files
        
        Args:
            file_paths: List of JSON file paths to merge
            output_path: Path for merged output file
            merge_strategy: "array" (create array) or "object" (merge objects)
        """
        self.logger.info(f"Merging {len(file_paths)} JSON files using {merge_strategy} strategy")
        
        if merge_strategy == "array":
            # Merge into array
            merged_data = []
            
            for file_path in file_paths:
                try:
                    data = self.load_json(file_path)
                    
                    if isinstance(data, list):
                        merged_data.extend(data)
                    else:
                        merged_data.append(data)
                        
                except Exception as e:
                    self.logger.error(f"Failed to load {file_path} for merging: {e}")
                    raise
            
        elif merge_strategy == "object":
            # Merge objects
            merged_data = {}
            
            for file_path in file_paths:
                try:
                    data = self.load_json(file_path)
                    
                    if isinstance(data, dict):
                        merged_data.update(data)
                    else:
                        # Use filename as key
                        key = Path(file_path).stem
                        merged_data[key] = data
                        
                except Exception as e:
                    self.logger.error(f"Failed to load {file_path} for merging: {e}")
                    raise
        else:
            raise ValueError(f"Unknown merge strategy: {merge_strategy}")
        
        # Save merged data
        self.save_json(merged_data, output_path)
        
        self.logger.info(f"Merged data saved to {output_path}")
    
    def validate_json_schema(self, data: Any, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate JSON data against a schema
        
        Args:
            data: JSON data to validate
            schema: JSON schema to validate against
            
        Returns:
            Validation result dictionary
        """
        self.logger.info("Validating JSON data against schema")
        
        try:
            import jsonschema
            
            jsonschema.validate(instance=data, schema=schema)
            
            result = {
                "valid": True,
                "errors": []
            }
            
            self.logger.info("JSON schema validation passed")
            
        except ImportError:
            self.logger.warning("jsonschema library not available, skipping validation")
            result = {
                "valid": None,
                "errors": ["jsonschema library not installed"]
            }
            
        except jsonschema.ValidationError as e:
            result = {
                "valid": False,
                "errors": [e.message],
                "path": list(e.absolute_path)
            }
            
            self.logger.error(f"JSON schema validation failed: {e.message}")
            
        except Exception as e:
            result = {
                "valid": False,
                "errors": [str(e)]
            }
            
            self.logger.error(f"JSON schema validation error: {e}")
        
        return result
    
    def filter_json_data(self, data: List[Dict[str, Any]], 
                        filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Filter JSON array data based on field values
        
        Args:
            data: List of dictionaries to filter
            filters: Dictionary of field_name: expected_value pairs
            
        Returns:
            Filtered list of dictionaries
        """
        if not isinstance(data, list):
            raise ValueError("Data must be a list of dictionaries")
        
        self.logger.info(f"Applying filters to {len(data)} records: {filters}")
        
        filtered_data = []
        
        for record in data:
            if not isinstance(record, dict):
                continue
            
            matches_all = True
            
            for field, expected_value in filters.items():
                try:
                    # Support nested field access
                    record_value = self.extract_json_path(record, field)
                    
                    # Handle different comparison types
                    if isinstance(expected_value, str) and expected_value.startswith('*'):
                        # Wildcard matching
                        pattern = expected_value[1:]  # Remove *
                        if pattern not in str(record_value):
                            matches_all = False
                            break
                    elif isinstance(expected_value, (list, tuple)):
                        # Value must be in list
                        if record_value not in expected_value:
                            matches_all = False
                            break
                    else:
                        # Exact match
                        if record_value != expected_value:
                            matches_all = False
                            break
                            
                except (ValueError, KeyError, TypeError):
                    # Field not found or path invalid
                    matches_all = False
                    break
            
            if matches_all:
                filtered_data.append(record)
        
        self.logger.info(f"Filter result: {len(filtered_data)} records match criteria")
        return filtered_data
    
    def transform_json_data(self, data: Any, 
                           transformations: Dict[str, str]) -> Any:
        """
        Transform JSON data by extracting and renaming fields
        
        Args:
            data: JSON data to transform
            transformations: Dict mapping new_field_name: source_path
            
        Returns:
            Transformed data
        """
        self.logger.info(f"Applying {len(transformations)} transformations to JSON data")
        
        if isinstance(data, list):
            # Transform each item in array
            return [self._transform_single_record(record, transformations) 
                   for record in data]
        elif isinstance(data, dict):
            # Transform single record
            return self._transform_single_record(data, transformations)
        else:
            # Can't transform primitive values
            return data
    
    def _transform_single_record(self, record: Dict[str, Any], 
                               transformations: Dict[str, str]) -> Dict[str, Any]:
        """
        Transform a single record
        
        Args:
            record: Dictionary to transform
            transformations: Field mapping
            
        Returns:
            Transformed dictionary
        """
        transformed = {}
        
        for new_field, source_path in transformations.items():
            try:
                value = self.extract_json_path(record, source_path)
                transformed[new_field] = value
            except (ValueError, KeyError, TypeError):
                # Field not found, set to None
                transformed[new_field] = None
                self.logger.debug(f"Transformation failed for {new_field}: {source_path}")
        
        return transformed
    
    def convert_to_test_data(self, data: Any) -> List[Dict[str, Any]]:
        """
        Convert various JSON structures to test data format (list of dicts)
        
        Args:
            data: JSON data in various formats
            
        Returns:
            Normalized list of test data dictionaries
        """
        self.logger.info("Converting JSON to test data format")
        
        if isinstance(data, list):
            # Already a list, ensure each item is a dict
            test_data = []
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    test_data.append(item)
                else:
                    # Wrap primitive in dict
                    test_data.append({"value": item, "index": i})
            return test_data
            
        elif isinstance(data, dict):
            # Check if it looks like test data structure
            if any(isinstance(v, list) for v in data.values()):
                # Looks like grouped test data, flatten it
                test_data = []
                for key, values in data.items():
                    if isinstance(values, list):
                        for value in values:
                            if isinstance(value, dict):
                                # Add group identifier
                                test_record = {"group": key, **value}
                                test_data.append(test_record)
                            else:
                                test_data.append({"group": key, "value": value})
                return test_data
            else:
                # Single record
                return [data]
        else:
            # Primitive value
            return [{"value": data}]