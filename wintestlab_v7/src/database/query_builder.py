"""
WinTestLab v7.0 - Query Builder
SQL query builder utility for SQLite operations
"""

from typing import Dict, List, Optional, Any, Union, Tuple
import logging

logger = logging.getLogger(__name__)

class QueryBuilder:
    """SQL query builder for SQLite database operations"""
    
    def __init__(self):
        self.operators = {
            'eq': '=',
            'ne': '!=', 
            'gt': '>',
            'gte': '>=',
            'lt': '<',
            'lte': '<=',
            'like': 'LIKE',
            'ilike': 'LIKE',  # SQLite is case-insensitive by default
            'in': 'IN',
            'not_in': 'NOT IN',
            'is_null': 'IS NULL',
            'is_not_null': 'IS NOT NULL',
            'between': 'BETWEEN'
        }
    
    def build_select(self, table: str, columns: List[str] = None, 
                    where: Dict[str, Any] = None, order_by: List[str] = None,
                    limit: int = None, offset: int = None, joins: List[str] = None) -> Dict[str, Any]:
        """Build a SELECT query"""
        
        # SELECT clause
        if columns:
            select_clause = f"SELECT {', '.join(columns)}"
        else:
            select_clause = "SELECT *"
        
        # FROM clause
        from_clause = f"FROM {table}"
        
        # JOIN clauses
        join_clause = ""
        if joins:
            join_clause = " " + " ".join(joins)
        
        # WHERE clause
        where_clause = ""
        params = []
        if where:
            where_conditions, where_params = self._build_where_clause(where)
            if where_conditions:
                where_clause = f" WHERE {where_conditions}"
                params.extend(where_params)
        
        # ORDER BY clause
        order_clause = ""
        if order_by:
            order_clause = f" ORDER BY {', '.join(order_by)}"
        
        # LIMIT and OFFSET
        limit_clause = ""
        if limit is not None:
            limit_clause = f" LIMIT {limit}"
            if offset is not None:
                limit_clause += f" OFFSET {offset}"
        
        sql = f"{select_clause} {from_clause}{join_clause}{where_clause}{order_clause}{limit_clause}"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_insert(self, table: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Build an INSERT query"""
        if not data:
            raise ValueError("Insert data cannot be empty")
        
        # Filter out None values for optional fields
        filtered_data = {k: v for k, v in data.items() if v is not None}
        
        columns = list(filtered_data.keys())
        placeholders = ['?' for _ in columns]
        values = list(filtered_data.values())
        
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        
        return {
            'sql': sql,
            'params': tuple(values)
        }
    
    def build_update(self, table: str, data: Dict[str, Any], 
                    where: Dict[str, Any]) -> Dict[str, Any]:
        """Build an UPDATE query"""
        if not data:
            raise ValueError("Update data cannot be empty")
        if not where:
            raise ValueError("WHERE clause required for UPDATE")
        
        # SET clause
        set_parts = []
        params = []
        
        for column, value in data.items():
            set_parts.append(f"{column} = ?")
            params.append(value)
        
        set_clause = f"SET {', '.join(set_parts)}"
        
        # WHERE clause
        where_conditions, where_params = self._build_where_clause(where)
        where_clause = f"WHERE {where_conditions}"
        params.extend(where_params)
        
        sql = f"UPDATE {table} {set_clause} {where_clause}"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_delete(self, table: str, where: Dict[str, Any]) -> Dict[str, Any]:
        """Build a DELETE query"""
        if not where:
            raise ValueError("WHERE clause required for DELETE")
        
        where_conditions, params = self._build_where_clause(where)
        where_clause = f"WHERE {where_conditions}"
        
        sql = f"DELETE FROM {table} {where_clause}"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_count(self, table: str, where: Dict[str, Any] = None, 
                   distinct_column: str = None) -> Dict[str, Any]:
        """Build a COUNT query"""
        
        # COUNT clause
        if distinct_column:
            count_clause = f"SELECT COUNT(DISTINCT {distinct_column})"
        else:
            count_clause = "SELECT COUNT(*)"
        
        # FROM clause
        from_clause = f"FROM {table}"
        
        # WHERE clause
        where_clause = ""
        params = []
        if where:
            where_conditions, where_params = self._build_where_clause(where)
            if where_conditions:
                where_clause = f" WHERE {where_conditions}"
                params.extend(where_params)
        
        sql = f"{count_clause} {from_clause}{where_clause}"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_exists(self, table: str, where: Dict[str, Any]) -> Dict[str, Any]:
        """Build an EXISTS query"""
        if not where:
            raise ValueError("WHERE clause required for EXISTS")
        
        where_conditions, params = self._build_where_clause(where)
        where_clause = f"WHERE {where_conditions}"
        
        sql = f"SELECT EXISTS(SELECT 1 FROM {table} {where_clause})"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_upsert(self, table: str, data: Dict[str, Any], 
                    conflict_columns: List[str]) -> Dict[str, Any]:
        """Build an INSERT OR REPLACE (UPSERT) query for SQLite"""
        if not data:
            raise ValueError("Upsert data cannot be empty")
        if not conflict_columns:
            raise ValueError("Conflict columns required for upsert")
        
        # Filter out None values
        filtered_data = {k: v for k, v in data.items() if v is not None}
        
        columns = list(filtered_data.keys())
        placeholders = ['?' for _ in columns]
        values = list(filtered_data.values())
        
        # Build the ON CONFLICT clause for SQLite (using INSERT OR REPLACE)
        sql = f"INSERT OR REPLACE INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        
        return {
            'sql': sql,
            'params': tuple(values)
        }
    
    def build_bulk_insert(self, table: str, data_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build a bulk INSERT query"""
        if not data_list:
            raise ValueError("Bulk insert data cannot be empty")
        
        # Get columns from first record, ensuring all records have same structure
        first_record = data_list[0]
        columns = list(first_record.keys())
        
        # Validate all records have the same columns
        for record in data_list:
            if set(record.keys()) != set(columns):
                raise ValueError("All records must have the same columns for bulk insert")
        
        placeholders = ['?' for _ in columns]
        placeholder_row = f"({', '.join(placeholders)})"
        values_clause = ', '.join([placeholder_row for _ in data_list])
        
        # Flatten all values in the correct order
        all_values = []
        for record in data_list:
            for column in columns:
                all_values.append(record[column])
        
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES {values_clause}"
        
        return {
            'sql': sql,
            'params': tuple(all_values)
        }
    
    def build_aggregate_query(self, table: str, aggregates: Dict[str, str],
                            where: Dict[str, Any] = None,
                            group_by: List[str] = None,
                            having: Dict[str, Any] = None,
                            order_by: List[str] = None) -> Dict[str, Any]:
        """Build an aggregate query with GROUP BY, HAVING, etc."""
        
        # SELECT clause with aggregates
        select_parts = []
        for alias, expression in aggregates.items():
            select_parts.append(f"{expression} as {alias}")
        
        if group_by:
            select_parts.extend(group_by)
        
        select_clause = f"SELECT {', '.join(select_parts)}"
        
        # FROM clause
        from_clause = f"FROM {table}"
        
        # WHERE clause
        where_clause = ""
        params = []
        if where:
            where_conditions, where_params = self._build_where_clause(where)
            if where_conditions:
                where_clause = f" WHERE {where_conditions}"
                params.extend(where_params)
        
        # GROUP BY clause
        group_clause = ""
        if group_by:
            group_clause = f" GROUP BY {', '.join(group_by)}"
        
        # HAVING clause
        having_clause = ""
        if having:
            having_conditions, having_params = self._build_where_clause(having)
            if having_conditions:
                having_clause = f" HAVING {having_conditions}"
                params.extend(having_params)
        
        # ORDER BY clause
        order_clause = ""
        if order_by:
            order_clause = f" ORDER BY {', '.join(order_by)}"
        
        sql = f"{select_clause} {from_clause}{where_clause}{group_clause}{having_clause}{order_clause}"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def _build_where_clause(self, conditions: Dict[str, Any]) -> Tuple[str, List[Any]]:
        """Build WHERE clause from conditions dictionary"""
        if not conditions:
            return "", []
        
        where_parts = []
        params = []
        
        for field, condition in conditions.items():
            if isinstance(condition, dict):
                # Complex condition with operator
                for operator, value in condition.items():
                    if operator in self.operators:
                        op_symbol = self.operators[operator]
                        
                        if operator in ['is_null', 'is_not_null']:
                            where_parts.append(f"{field} {op_symbol}")
                        elif operator == 'between':
                            if not isinstance(value, (list, tuple)) or len(value) != 2:
                                raise ValueError("BETWEEN operator requires a list/tuple of 2 values")
                            where_parts.append(f"{field} {op_symbol} ? AND ?")
                            params.extend(value)
                        elif operator in ['in', 'not_in']:
                            if not isinstance(value, (list, tuple)):
                                raise ValueError(f"{operator} operator requires a list/tuple of values")
                            placeholders = ', '.join(['?' for _ in value])
                            where_parts.append(f"{field} {op_symbol} ({placeholders})")
                            params.extend(value)
                        elif operator == 'ilike':
                            # For case-insensitive LIKE in SQLite
                            where_parts.append(f"LOWER({field}) LIKE LOWER(?)")
                            params.append(value)
                        else:
                            where_parts.append(f"{field} {op_symbol} ?")
                            params.append(value)
                    else:
                        raise ValueError(f"Unknown operator: {operator}")
            else:
                # Simple equality condition
                where_parts.append(f"{field} = ?")
                params.append(condition)
        
        return " AND ".join(where_parts), params
    
    def build_pagination_query(self, base_query: str, page: int = 1, 
                             page_size: int = 50, count_query: str = None) -> Dict[str, Any]:
        """Build paginated query with total count"""
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 50
        
        offset = (page - 1) * page_size
        paginated_query = f"{base_query} LIMIT {page_size} OFFSET {offset}"
        
        result = {
            'data_query': paginated_query,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'offset': offset
            }
        }
        
        if count_query:
            result['count_query'] = count_query
        
        return result
    
    def build_search_query(self, table: str, search_fields: List[str], 
                          search_term: str, additional_where: Dict[str, Any] = None,
                          order_by: List[str] = None, limit: int = None) -> Dict[str, Any]:
        """Build a full-text search query"""
        if not search_fields or not search_term:
            raise ValueError("Search fields and search term are required")
        
        # Build search conditions (case-insensitive)
        search_conditions = []
        search_params = []
        
        # Clean and prepare search term
        clean_term = f"%{search_term.strip()}%"
        
        for field in search_fields:
            search_conditions.append(f"LOWER({field}) LIKE LOWER(?)")
            search_params.append(clean_term)
        
        search_where = f"({' OR '.join(search_conditions)})"
        
        # Combine with additional where conditions
        all_conditions = []
        all_params = []
        
        all_conditions.append(search_where)
        all_params.extend(search_params)
        
        if additional_where:
            additional_conditions, additional_params = self._build_where_clause(additional_where)
            if additional_conditions:
                all_conditions.append(additional_conditions)
                all_params.extend(additional_params)
        
        # Build final query
        where_clause = f"WHERE {' AND '.join(all_conditions)}"
        
        # ORDER BY clause
        order_clause = ""
        if order_by:
            order_clause = f" ORDER BY {', '.join(order_by)}"
        
        # LIMIT clause
        limit_clause = ""
        if limit:
            limit_clause = f" LIMIT {limit}"
        
        sql = f"SELECT * FROM {table} {where_clause}{order_clause}{limit_clause}"
        
        return {
            'sql': sql,
            'params': tuple(all_params)
        }
    
    def build_date_range_query(self, table: str, date_field: str, 
                             start_date: str = None, end_date: str = None,
                             additional_where: Dict[str, Any] = None) -> Dict[str, Any]:
        """Build a date range query"""
        conditions = []
        params = []
        
        # Add date range conditions
        if start_date:
            conditions.append(f"{date_field} >= ?")
            params.append(start_date)
        
        if end_date:
            conditions.append(f"{date_field} <= ?")
            params.append(end_date)
        
        # Add additional where conditions
        if additional_where:
            additional_conditions, additional_params = self._build_where_clause(additional_where)
            if additional_conditions:
                conditions.append(additional_conditions)
                params.extend(additional_params)
        
        where_clause = ""
        if conditions:
            where_clause = f"WHERE {' AND '.join(conditions)}"
        
        sql = f"SELECT * FROM {table} {where_clause} ORDER BY {date_field} DESC"
        
        return {
            'sql': sql,
            'params': tuple(params)
        }
    
    def build_backup_query(self, table: str) -> str:
        """Build a query to backup table data"""
        return f"SELECT * FROM {table}"
    
    def build_table_info_query(self, table: str) -> str:
        """Build a query to get table schema information"""
        return f"PRAGMA table_info({table})"
    
    def build_index_info_query(self, table: str) -> str:
        """Build a query to get index information for a table"""
        return f"PRAGMA index_list({table})"