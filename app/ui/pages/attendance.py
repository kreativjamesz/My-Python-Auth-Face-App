import customtkinter as ctk
from datetime import datetime
from app.ui.widget.gradient_button import GradientButton
from app.ui.widget.data_table import DataTable, AsyncDataTable
from app.services.attendance_service import AttendanceService
from app.services.pagination import PaginationParams, PaginationService
import threading

class AttendancePage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        
        # Pagination state - Latest first (DESC order)
        self.current_pagination_params = PaginationService.create_params(
            page=1,
            limit=50,  # More records for attendance
            sort_by="timestamp",
            sort_order="DESC"  # Latest attendance first
        )
        self.current_pagination_result = None
        
        try:
            self._build()
        except Exception as e:
            print(f"❌ Error building attendance page: {e}")
            self._build_fallback()
    
    def _build(self):
        # Main container
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header section
        header_frame = ctk.CTkFrame(self, corner_radius=15)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="📹 Attendance Tracking",
            font=ctk.CTkFont(size=32, weight="bold")
        )
        title_label.grid(row=0, column=0, sticky="w", padx=30, pady=20)
        
        # Control buttons
        controls_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        controls_frame.grid(row=0, column=1, sticky="e", padx=30, pady=20)
        
        try:
            start_btn = GradientButton(
                controls_frame,
                text="📷 Start Camera",
                command=self._start_camera,
                width=130,
                height=40,
                start_color="#10b981",
                end_color="#047857",
                corner_radius=20
            )
            start_btn.pack(side="left", padx=(0, 10))
            
            stop_btn = GradientButton(
                controls_frame,
                text="⏹️ Stop",
                command=self._stop_camera,
                width=100,
                height=40,
                start_color="#ef4444",
                end_color="#dc2626",
                corner_radius=20
            )
            stop_btn.pack(side="left")
        except:
            start_btn = ctk.CTkButton(
                controls_frame,
                text="📷 Start Camera",
                command=self._start_camera,
                width=130,
                height=40,
                fg_color="#10b981",
                corner_radius=20
            )
            start_btn.pack(side="left", padx=(0, 10))
            
            stop_btn = ctk.CTkButton(
                controls_frame,
                text="⏹️ Stop",
                command=self._stop_camera,
                width=100,
                height=40,
                fg_color="#ef4444",
                corner_radius=20
            )
            stop_btn.pack(side="left")
        
        # Main content area
        content_frame = ctk.CTkFrame(self, corner_radius=15)
        content_frame.grid(row=1, column=0, sticky="nsew")
        content_frame.grid_columnconfigure((0, 1), weight=1)
        content_frame.grid_rowconfigure(0, weight=1)
        
        # Camera section
        camera_frame = ctk.CTkFrame(content_frame, corner_radius=10)
        camera_frame.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=20)
        camera_frame.grid_columnconfigure(0, weight=1)
        camera_frame.grid_rowconfigure(1, weight=1)
        
        camera_title = ctk.CTkLabel(
            camera_frame,
            text="📹 Face Recognition Camera",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        camera_title.grid(row=0, column=0, pady=(20, 10))
        
        # Camera placeholder
        camera_placeholder = ctk.CTkFrame(camera_frame, corner_radius=10)
        camera_placeholder.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        
        camera_label = ctk.CTkLabel(
            camera_placeholder,
            text="📷\n\nCamera Feed\nComing Soon!\n\nFeatures:\n• Real-time face detection\n• Student recognition\n• Automatic attendance marking\n• Live preview\n• Multiple face detection",
            font=ctk.CTkFont(size=16),
            text_color=("gray60", "gray40"),
            justify="center"
        )
        camera_label.pack(expand=True, fill="both", padx=20, pady=20)
        
        # Attendance log section with search and pagination
        log_frame = ctk.CTkFrame(content_frame, corner_radius=10)
        log_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(2, weight=1)  # Table row expands
        
        # Header with search
        header_frame = ctk.CTkFrame(log_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_columnconfigure(1, weight=1)
        
        log_title = ctk.CTkLabel(
            header_frame,
            text="📋 Attendance Records",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        log_title.grid(row=0, column=0, sticky="w")
        
        # Search section
        search_frame = ctk.CTkFrame(log_frame, fg_color="transparent")
        search_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        search_frame.grid_columnconfigure(1, weight=1)
        
        search_label = ctk.CTkLabel(
            search_frame,
            text="🔍",
            font=ctk.CTkFont(size=14)
        )
        search_label.grid(row=0, column=0, sticky="w")
        
        self.attendance_search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search attendance...",
            height=32,
            font=ctk.CTkFont(size=12)
        )
        self.attendance_search_entry.grid(row=0, column=1, sticky="ew", padx=(5, 5))
        self.attendance_search_entry.bind('<KeyRelease>', self._on_attendance_search_change)
        
        # Refresh button
        refresh_btn = ctk.CTkButton(
            search_frame,
            text="🔄",
            command=self._refresh_attendance_data,
            width=40,
            height=32,
            font=ctk.CTkFont(size=12)
        )
        refresh_btn.grid(row=0, column=2, sticky="e")
        
        # Attendance table with pagination
        self.attendance_table = DataTable(
            log_frame,
            headers=["ID", "Student Number", "Full Name", "Section", "Date", "Time", "Status", "Actions"],
            data=[],  # Will be loaded asynchronously
            height=300,
            on_select=self._on_attendance_select,
            on_double_click=self._on_attendance_double_click,
            on_edit=self._edit_attendance_dialog,
            on_delete=self._delete_attendance_dialog,
            searchable=False,  # Using external search
            show_toolbar=False,  # Using external controls
            show_pagination=True,  # Enable pagination
            on_page_change=self._on_attendance_page_change,
            font_size=11,
            header_font_size=12
        )
        self.attendance_table.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        
        # Statistics at bottom
        stats_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        stats_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        current_date = datetime.now().strftime("%B %d, %Y")
        date_label = ctk.CTkLabel(
            stats_frame,
            text=f"📅 {current_date}",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        date_label.grid(row=0, column=0, pady=10)
        
        # Load real attendance stats
        self._load_and_display_attendance_stats(stats_frame)
        
        # Load initial attendance data
        self._load_attendance_async()
    
    def _create_attendance_entry(self, parent, name, student_no, time, status, row):
        """Create an attendance log entry"""
        entry_frame = ctk.CTkFrame(parent, corner_radius=8)
        entry_frame.grid(row=row, column=0, sticky="ew", pady=5, padx=5)
        entry_frame.grid_columnconfigure(1, weight=1)
        
        # Status icon
        status_color = "#10b981" if "Present" in status else "#f59e0b" if "Late" in status else "#ef4444"
        status_label = ctk.CTkLabel(
            entry_frame,
            text=status.split()[0],  # Just the emoji
            font=ctk.CTkFont(size=20),
            width=40
        )
        status_label.grid(row=0, column=0, padx=(15, 10), pady=10)
        
        # Student info
        info_frame = ctk.CTkFrame(entry_frame, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        
        name_label = ctk.CTkLabel(
            info_frame,
            text=name,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w"
        )
        name_label.pack(anchor="w")
        
        details_label = ctk.CTkLabel(
            info_frame,
            text=f"{student_no} • {time}",
            font=ctk.CTkFont(size=12),
            text_color=("gray60", "gray40"),
            anchor="w"
        )
        details_label.pack(anchor="w")
        
        # Status text
        status_text = ctk.CTkLabel(
            entry_frame,
            text=status.split()[-1],  # Just the status word
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=status_color,
            width=80
        )
        status_text.grid(row=0, column=2, padx=(10, 15), pady=10)
    
    def _create_stat_item(self, parent, title, value, col):
        """Create a statistics item"""
        stat_frame = ctk.CTkFrame(parent, corner_radius=8)
        stat_frame.grid(row=0, column=col, sticky="ew", padx=5, pady=10)
        
        title_label = ctk.CTkLabel(
            stat_frame,
            text=title,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        title_label.pack(pady=(10, 2))
        
        value_label = ctk.CTkLabel(
            stat_frame,
            text=value,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=("#1f538d", "#4a9eff")
        )
        value_label.pack(pady=(0, 10))
    
    def _load_attendance_async(self):
        """Load attendance data asynchronously with pagination (latest first)"""
        def load_data():
            try:
                # Use paginated service with descending order
                table_data, pagination_result = AttendanceService.get_attendance_for_table_paginated(
                    self.current_pagination_params
                )
                
                # Add Actions column to each row
                enhanced_data = []
                for row in table_data:
                    # Add action buttons as the last column
                    enhanced_row = list(row) + ["✏️ 🗑️"]  # Edit and Delete icons
                    enhanced_data.append(enhanced_row)
                
                # Store pagination result
                self.current_pagination_result = pagination_result
                
                # Update table in main thread
                self.after(0, lambda: self._update_attendance_table_with_pagination(enhanced_data, pagination_result))
                print(f"✅ Loaded page {pagination_result.page} with {len(enhanced_data)} attendance records (latest first)")
                
            except Exception as e:
                print(f"❌ Error loading attendance: {e}")
                self.after(0, lambda: self.attendance_table.update_data(data=[["Error loading data", "", "", "", "", "", "", ""]]))
        
        thread = threading.Thread(target=load_data, daemon=True)
        thread.start()
    
    def _update_attendance_table_with_pagination(self, data, pagination_result):
        """Update table with data and pagination info"""
        # Update table data
        self.attendance_table.update_data(data=data)
        
        # Update pagination
        self.attendance_table.update_pagination(pagination_result)
    
    def _on_attendance_page_change(self, page: int, limit: int = None):
        """Handle page change from pagination controls"""
        # Update pagination parameters
        self.current_pagination_params.page = page
        if limit:
            self.current_pagination_params.limit = limit
        
        print(f"📄 Changing to attendance page {page} (limit: {self.current_pagination_params.limit})")
        
        # Reload data with new parameters
        self._load_attendance_async()
    
    def _on_attendance_search_change(self, event):
        """Handle search entry changes with pagination"""
        search_term = self.attendance_search_entry.get().strip()
        
        # Update search term in pagination params
        self.current_pagination_params.search_term = search_term
        self.current_pagination_params.page = 1  # Reset to first page when searching
        
        if len(search_term) >= 2:  # Start searching after 2 characters
            print(f"🔍 Searching attendance for: {search_term}")
            self._load_attendance_async()  # Use the same async loading with search term
        elif len(search_term) == 0:
            # Clear search and refresh
            print("🔍 Clearing attendance search")
            self._load_attendance_async()
    
    def _refresh_attendance_data(self):
        """Refresh attendance data"""
        print("🔄 Refreshing attendance data...")
        self._load_attendance_async()
    
    def _edit_attendance_dialog(self, row_data):
        """Edit attendance record dialog"""
        if not row_data:
            return
        
        attendance_id = row_data[0]
        student_name = row_data[2]
        current_status = row_data[6]
        
        # Simple status edit dialog
        from tkinter import messagebox
        
        # Create options dialog
        dialog = ctk.CTkInputDialog(
            text=f"Edit status for {student_name}\nCurrent: {current_status}\nEnter new status (present/late/absent):",
            title="Edit Attendance"
        )
        new_status = dialog.get_input()
        
        if new_status and new_status.lower() in ['present', 'late', 'absent']:
            # TODO: Implement actual edit in database
            print(f"✏️ Would update attendance {attendance_id}: {current_status} → {new_status}")
            messagebox.showinfo("Info", f"Edit functionality would update status to: {new_status}")
        elif new_status:
            messagebox.showerror("Error", "Status must be: present, late, or absent")
    
    def _delete_attendance_dialog(self, row_data):
        """Delete attendance record confirmation"""
        if not row_data:
            return
        
        attendance_id = row_data[0]
        student_name = row_data[2]
        attendance_date = row_data[4]
        
        from tkinter import messagebox
        
        # Confirm deletion
        result = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete attendance record?\n\nStudent: {student_name}\nDate: {attendance_date}\n\nThis action cannot be undone."
        )
        
        if result:
            # TODO: Implement actual delete in database
            print(f"🗑️ Would delete attendance {attendance_id}: {student_name} on {attendance_date}")
            messagebox.showinfo("Info", f"Delete functionality would remove attendance record for {student_name}")
    
    def _load_and_display_attendance_stats(self, parent):
        """Load and display real attendance statistics"""
        # Create stats immediately with loading text
        self._create_stat_item(parent, "✅ Present", "Loading...", 1)
        self._create_stat_item(parent, "⏰ Late", "Loading...", 2)
        self._create_stat_item(parent, "❌ Absent", "Loading...", 3)
        
        # Store parent reference for updating
        self.attendance_stats_parent = parent
        
        def load_stats():
            try:
                stats = AttendanceService.get_attendance_stats()
                # Update UI in main thread
                self.after(0, lambda: self._update_attendance_stats_display(stats))
            except Exception as e:
                print(f"❌ Error loading attendance stats: {e}")
                # Show error stats
                error_stats = {"present": "Error", "late": "Error", "absent": "Error"}
                self.after(0, lambda: self._update_attendance_stats_display(error_stats))
        
        thread = threading.Thread(target=load_stats, daemon=True)
        thread.start()
    
    def _update_attendance_stats_display(self, stats):
        """Update existing attendance stats display"""
        # Find and update existing stat widgets instead of recreating
        if hasattr(self, 'attendance_stats_parent') and self.attendance_stats_parent.winfo_exists():
            # Clear and recreate stats
            children = self.attendance_stats_parent.winfo_children()
            for widget in children[1:]:  # Skip date label
                widget.destroy()
            
            self._create_stat_item(self.attendance_stats_parent, "✅ Present", str(stats.get("present", 0)), 1)
            self._create_stat_item(self.attendance_stats_parent, "⏰ Late", str(stats.get("late", 0)), 2)
            self._create_stat_item(self.attendance_stats_parent, "❌ Absent", str(stats.get("absent", 0)), 3)
    
    def _on_attendance_select(self, row_data):
        """Handle attendance selection in table"""
        if row_data:
            attendance_id = row_data[0]
            student_number = row_data[1]
            student_name = row_data[2]
            status = row_data[5]
            print(f"📋 Selected attendance: {student_name} ({student_number}) - {status}")
    
    def _on_attendance_double_click(self, row_data):
        """Handle attendance double click in table"""
        if row_data:
            attendance_id = row_data[0]
            student_name = row_data[2]
            print(f"✏️ Edit attendance: {student_name} (ID: {attendance_id})")
            # TODO: Open edit attendance dialog
    
    def _start_camera(self):
        """Handle start camera button click"""
        print("🔄 Starting camera for face recognition...")
        # TODO: Implement camera functionality
        # For now, just refresh attendance table to show latest data
        self._refresh_attendance_data()
        
    def _stop_camera(self):
        """Handle stop camera button click"""
        print("🔄 Stopping camera...")
        # TODO: Implement camera stop functionality
    
    def _build_fallback(self):
        """Build fallback attendance page when main build fails"""
        try:
            error_label = ctk.CTkLabel(
                self,
                text="⚠️ Attendance Page Error\n\nUnable to load attendance page properly.\nPlease check your database connection.",
                font=ctk.CTkFont(size=16),
                text_color=("gray60", "gray40"),
                justify="center"
            )
            error_label.pack(expand=True, fill="both", padx=50, pady=50)
        except Exception as e:
            print(f"❌ Error creating fallback attendance page: {e}")
