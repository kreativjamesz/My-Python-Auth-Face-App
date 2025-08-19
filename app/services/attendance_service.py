"""
AttendanceService - Specific operations for attendance data
Built on top of DataService for reusable database operations
Now with pagination support!
"""

from typing import List, Dict, Optional
from datetime import datetime, date
from app.services.data_service import DataService
from app.services.pagination import PaginationParams, PaginationResult, PaginationService, get_pagination_defaults

class AttendanceService:
    """Service class for attendance-related database operations"""
    
    @staticmethod
    def get_all_attendance(limit: int = 100) -> List[Dict]:
        """Get all attendance records with student info"""
        query = """
            SELECT 
                a.id,
                a.student_id,
                a.timestamp,
                a.status,
                s.student_number,
                s.first_name,
                s.last_name,
                s.section
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.timestamp DESC
            LIMIT %s
        """
        return DataService.execute_query(query, (limit,)) or []
    
    @staticmethod
    def get_today_attendance() -> List[Dict]:
        """Get today's attendance records"""
        today = date.today()
        query = """
            SELECT 
                a.id,
                a.student_id,
                a.timestamp,
                a.status,
                s.student_number,
                s.first_name,
                s.last_name,
                s.section
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE DATE(a.timestamp) = %s
            ORDER BY a.timestamp DESC
        """
        return DataService.execute_query(query, (today,)) or []
    
    @staticmethod
    def get_attendance_by_student(student_id: int, limit: int = 50) -> List[Dict]:
        """Get attendance records for specific student"""
        query = """
            SELECT 
                a.id,
                a.timestamp,
                a.status,
                s.student_number,
                s.first_name,
                s.last_name
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE a.student_id = %s
            ORDER BY a.timestamp DESC
            LIMIT %s
        """
        return DataService.execute_query(query, (student_id, limit)) or []
    
    @staticmethod
    def create_attendance(student_id: int, status: str = "present") -> bool:
        """Create new attendance record"""
        attendance_data = {
            "student_id": student_id,
            "status": status,
            "timestamp": datetime.now()
        }
        return DataService.create("attendance", attendance_data)
    
    @staticmethod
    def update_attendance(attendance_id: int, status: str) -> bool:
        """Update attendance status"""
        return DataService.update("attendance", attendance_id, {"status": status})
    
    @staticmethod
    def delete_attendance(attendance_id: int) -> bool:
        """Delete attendance record"""
        return DataService.delete("attendance", attendance_id)
    
    @staticmethod
    def get_attendance_stats(target_date: date = None) -> Dict[str, int]:
        """Get attendance statistics for a specific date"""
        if target_date is None:
            target_date = date.today()
        
        # Count by status
        query = """
            SELECT 
                status,
                COUNT(*) as count
            FROM attendance 
            WHERE DATE(timestamp) = %s
            GROUP BY status
        """
        results = DataService.execute_query(query, (target_date,)) or []
        
        # Convert to dictionary with default values
        stats = {"present": 0, "late": 0, "absent": 0}
        for row in results:
            stats[row["status"]] = row["count"]
        
        # Add total
        stats["total"] = sum(stats.values())
        
        return stats
    
    @staticmethod
    def get_attendance_for_table(limit: int = 100) -> List[List]:
        """Get attendance data formatted for table display"""
        attendance = AttendanceService.get_all_attendance(limit)
        
        # Convert to list of lists for table display
        table_data = []
        for record in attendance:
            # Format timestamp
            timestamp = record.get("timestamp", "")
            if timestamp:
                formatted_time = timestamp.strftime("%Y-%m-%d %H:%M:%S") if hasattr(timestamp, 'strftime') else str(timestamp)
            else:
                formatted_time = ""
            
            # Format status with emoji
            status = record.get("status", "")
            status_display = {
                "present": "✅ Present",
                "late": "⏰ Late", 
                "absent": "❌ Absent"
            }.get(status, status)
            
            row = [
                record.get("id", ""),
                record.get("student_number", ""),
                f"{record.get('first_name', '')} {record.get('last_name', '')}".strip(),
                record.get("section", ""),
                formatted_time,
                status_display
            ]
            table_data.append(row)
        
        return table_data
    
    @staticmethod
    def get_table_headers() -> List[str]:
        """Get table headers for attendance table"""
        return ["ID", "Student Number", "Full Name", "Section", "Timestamp", "Status"]
    
    @staticmethod
    def search_attendance(search_term: str, limit: int = 100) -> List[Dict]:
        """Search attendance by student name or number"""
        query = """
            SELECT 
                a.id,
                a.student_id,
                a.timestamp,
                a.status,
                s.student_number,
                s.first_name,
                s.last_name,
                s.section
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE s.first_name LIKE %s 
               OR s.last_name LIKE %s 
               OR s.student_number LIKE %s
            ORDER BY a.timestamp DESC
            LIMIT %s
        """
        search_param = f"%{search_term}%"
        return DataService.execute_query(query, (search_param, search_param, search_param, limit)) or []
    
    @staticmethod
    def get_attendance_by_date_range(start_date: date, end_date: date) -> List[Dict]:
        """Get attendance records within date range"""
        query = """
            SELECT 
                a.id,
                a.student_id,
                a.timestamp,
                a.status,
                s.student_number,
                s.first_name,
                s.last_name,
                s.section
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE DATE(a.timestamp) BETWEEN %s AND %s
            ORDER BY a.timestamp DESC
        """
        return DataService.execute_query(query, (start_date, end_date)) or []
    
    # ========== PAGINATION METHODS ==========
    
    @staticmethod
    def get_attendance_paginated(pagination_params: PaginationParams = None) -> PaginationResult:
        """
        Get attendance with pagination - like axios.get('/attendance', { params: { page, limit, search } })
        Returns latest attendance first (descending order)
        
        Args:
            pagination_params: Pagination parameters (optional, uses defaults if None)
        
        Returns:
            PaginationResult with attendance data and pagination metadata
        """
        if pagination_params is None:
            defaults = get_pagination_defaults("attendance")
            pagination_params = PaginationService.create_params(
                sort_by="timestamp",
                sort_order="DESC",  # Latest first
                **defaults
            )
        
        # Base query with JOIN to get student information
        base_query = """
            SELECT 
                a.id,
                s.student_number,
                CONCAT(s.first_name, ' ', s.last_name) as full_name,
                s.section,
                DATE(a.timestamp) as attendance_date,
                TIME(a.timestamp) as check_in_time,
                a.status,
                a.timestamp as timestamp
            FROM attendance a
            JOIN students s ON a.student_id = s.id
        """
        
        # Add search conditions if search term exists
        where_conditions = []
        query_params = []
        
        if pagination_params.search_term:
            search_conditions = [
                "s.student_number LIKE %s",
                "s.first_name LIKE %s", 
                "s.last_name LIKE %s",
                "s.section LIKE %s",
                "a.status LIKE %s"
            ]
            where_conditions.append(f"({' OR '.join(search_conditions)})")
            search_param = f"%{pagination_params.search_term}%"
            query_params.extend([search_param] * 5)
        
        # Add filter conditions
        for field, value in pagination_params.filters.items():
            if value is not None and value != "":
                if field == "status":
                    where_conditions.append("a.status = %s")
                    query_params.append(value)
                elif field == "section":
                    where_conditions.append("s.section = %s")
                    query_params.append(value)
                elif field == "date":
                    where_conditions.append("DATE(a.timestamp) = %s")
                    query_params.append(value)
        
        # Build final query
        if where_conditions:
            base_query += " WHERE " + " AND ".join(where_conditions)
        
        # Define allowed sort columns
        allowed_sort_columns = ["id", "student_number", "full_name", "section", "attendance_date", "check_in_time", "status", "timestamp"]
        
        # Use DataService pagination with custom query
        return DataService.get_paginated_with_query(
            base_query=base_query,
            pagination_params=pagination_params,
            query_params=tuple(query_params),
            allowed_sort_columns=allowed_sort_columns
        )
    
    @staticmethod
    def get_attendance_for_table_paginated(pagination_params: PaginationParams = None) -> tuple:
        """
        Get paginated attendance data formatted for table display
        
        Returns:
            Tuple of (table_data, pagination_result)
        """
        result = AttendanceService.get_attendance_paginated(pagination_params)
        
        # Convert to table format
        table_data = []
        for record in result.data:
            row = [
                record.get("id", ""),
                record.get("student_number", ""),
                record.get("full_name", ""),
                record.get("section", ""),
                record.get("attendance_date", "").strftime("%Y-%m-%d") if record.get("attendance_date") else "",
                record.get("check_in_time", "").strftime("%H:%M:%S") if record.get("check_in_time") else "",
                record.get("status", "")
            ]
            table_data.append(row)
        
        return table_data, result
    
    @staticmethod
    def search_attendance_paginated(
        search_term: str, 
        pagination_params: PaginationParams = None
    ) -> PaginationResult:
        """
        Search attendance with pagination
        
        Args:
            search_term: Search term
            pagination_params: Pagination parameters (optional)
        
        Returns:
            PaginationResult with matching attendance records
        """
        if pagination_params is None:
            defaults = get_pagination_defaults("attendance")
            pagination_params = PaginationService.create_params(
                sort_by="timestamp",
                sort_order="DESC",  # Latest first
                **defaults
            )
        
        # Set search term in pagination params
        pagination_params.search_term = search_term
        
        return AttendanceService.get_attendance_paginated(pagination_params)
    
    @staticmethod
    def get_attendance_by_status_paginated(
        status: str,
        pagination_params: PaginationParams = None
    ) -> PaginationResult:
        """
        Get attendance by status with pagination
        
        Args:
            status: Attendance status (present, late, absent)
            pagination_params: Pagination parameters (optional)
        
        Returns:
            PaginationResult with attendance records of the specified status
        """
        if pagination_params is None:
            defaults = get_pagination_defaults("attendance")
            pagination_params = PaginationService.create_params(
                sort_by="timestamp",
                sort_order="DESC",  # Latest first
                **defaults
            )
        
        # Add status filter
        pagination_params.filters = {"status": status}
        
        return AttendanceService.get_attendance_paginated(pagination_params)
    
    @staticmethod
    def get_attendance_by_date_paginated(
        attendance_date: date,
        pagination_params: PaginationParams = None
    ) -> PaginationResult:
        """
        Get attendance by date with pagination
        
        Args:
            attendance_date: Date to filter by
            pagination_params: Pagination parameters (optional)
        
        Returns:
            PaginationResult with attendance records for the specified date
        """
        if pagination_params is None:
            defaults = get_pagination_defaults("attendance")
            pagination_params = PaginationService.create_params(
                sort_by="timestamp",
                sort_order="DESC",  # Latest first
                **defaults
            )
        
        # Add date filter
        pagination_params.filters = {"date": attendance_date}
        
        return AttendanceService.get_attendance_paginated(pagination_params)

# Convenience functions for easy access
def get_today_attendance():
    """Convenience function to get today's attendance"""
    return AttendanceService.get_today_attendance()

def get_attendance_stats():
    """Convenience function to get attendance stats"""
    return AttendanceService.get_attendance_stats()

def create_attendance(student_id, status="present"):
    """Convenience function to create attendance"""
    return AttendanceService.create_attendance(student_id, status)
