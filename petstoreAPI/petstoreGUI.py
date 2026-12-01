import json
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


PetRow = tuple[str, str, str, str]


class ApiError(Exception):
    pass


class PetStoreApp:
    def __init__(self, window: tk.Tk) -> None:
        self.window = window
        self.window.title("Pet Store API Client")
        self.window.geometry("900x650")
        self.window.minsize(720, 480)

        self.entries: dict[str, ttk.Entry] = {}
        self.api_base_url_var = tk.StringVar(value="http://localhost:8080/v2")
        self.status_var = tk.StringVar(value="available")
        self.count_var = tk.StringVar(value="0 pets")
        self.message_var = tk.StringVar(
            value="Connecting to the Petstore API..."
        )
        self._busy = False
        self._action_buttons: list[ttk.Button] = []

        self._build_interface()
        self.window.after(0, self.refresh_pets)

    def _build_interface(self) -> None:
        heading = ttk.Label(
            self.window,
            text="Pet Store",
            font=("TkDefaultFont", 20, "bold"),
        )
        heading.pack(anchor="w", padx=20, pady=(18, 2))

        subtitle = ttk.Label(
            self.window,
            text="Manage pet records through the Petstore REST API",
        )
        subtitle.pack(anchor="w", padx=20, pady=(0, 14))

        connection_frame = ttk.Frame(self.window, padding=(20, 0, 20, 14))
        connection_frame.pack(fill="x")
        ttk.Label(connection_frame, text="API base URL").pack(side="left", padx=(0, 8))
        self.api_base_url_entry = ttk.Entry(
            connection_frame, textvariable=self.api_base_url_var
        )
        self.api_base_url_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.refresh_button = ttk.Button(
            connection_frame, text="Refresh", command=self.refresh_pets
        )
        self.refresh_button.pack(side="left")
        self._action_buttons.append(self.refresh_button)

        table_frame = ttk.Frame(self.window, padding=(20, 0, 20, 12))
        table_frame.pack(fill="both", expand=True)
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(1, weight=1)

        table_heading = ttk.Label(
            table_frame, text="Pets", font=("TkDefaultFont", 12, "bold")
        )
        table_heading.grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.pet_table = ttk.Treeview(
            table_frame,
            columns=("id", "name", "category", "status"),
            show="headings",
            selectmode="browse",
        )
        self.pet_table.heading("id", text="ID")
        self.pet_table.heading("name", text="Name")
        self.pet_table.heading("category", text="Category")
        self.pet_table.heading("status", text="Status")
        self.pet_table.column("id", width=90, anchor="center", stretch=False)
        self.pet_table.column("name", width=220)
        self.pet_table.column("category", width=220)
        self.pet_table.column("status", width=140, anchor="center", stretch=False)
        self.pet_table.grid(row=1, column=0, sticky="nsew")
        self.pet_table.bind("<<TreeviewSelect>>", self._on_pet_selected)

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.pet_table.yview
        )
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.pet_table.configure(yscrollcommand=scrollbar.set)

        table_footer = ttk.Frame(table_frame)
        table_footer.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Label(table_footer, textvariable=self.message_var).pack(side="left")
        ttk.Label(table_footer, textvariable=self.count_var).pack(side="right")

        editor_frame = ttk.LabelFrame(
            self.window, text="Pet information", padding=16
        )
        editor_frame.pack(fill="x", padx=20, pady=(0, 20))

        fields_frame = ttk.Frame(editor_frame)
        fields_frame.pack(fill="x")
        for field, label in (
            ("id", "ID (auto on add)"),
            ("name", "Name"),
            ("category", "Category"),
        ):
            field_frame = ttk.Frame(fields_frame)
            field_frame.pack(side="left", fill="x", expand=True, padx=(0, 12))
            ttk.Label(field_frame, text=label).pack(anchor="w", pady=(0, 4))
            entry = ttk.Entry(field_frame)
            entry.pack(fill="x")
            self.entries[field] = entry

        status_frame = ttk.Frame(fields_frame)
        status_frame.pack(side="left", fill="x", expand=True)
        ttk.Label(status_frame, text="Status").pack(anchor="w", pady=(0, 4))
        status_picker = ttk.Combobox(
            status_frame,
            textvariable=self.status_var,
            values=("available", "pending", "sold"),
            state="readonly",
        )
        status_picker.pack(fill="x")

        buttons_frame = ttk.Frame(editor_frame)
        buttons_frame.pack(fill="x", pady=(14, 0))
        self.add_button = ttk.Button(
            buttons_frame, text="Add Pet", command=self.add_pet
        )
        self.add_button.pack(side="left", padx=(0, 8))
        self.save_button = ttk.Button(
            buttons_frame, text="Save Changes", command=self.update_pet
        )
        self.save_button.pack(side="left", padx=(0, 8))
        self.delete_button = ttk.Button(
            buttons_frame, text="Delete Pet", command=self.delete_pet
        )
        self.delete_button.pack(side="left", padx=(0, 8))
        self._action_buttons.extend(
            (self.add_button, self.save_button, self.delete_button)
        )
        ttk.Button(
            buttons_frame, text="Clear Fields", command=self.clear_fields
        ).pack(side="right")

    def _read_form(
        self, *, require_id: bool = True
    ) -> tuple[str, str, str, str] | None:
        raw_id = self.entries["id"].get().strip()
        if not raw_id and not require_id:
            pet_id = ""
        else:
            try:
                pet_id = str(int(raw_id))
            except ValueError:
                messagebox.showwarning(
                    "Invalid ID", "Enter a whole-number pet ID."
                )
                self.entries["id"].focus_set()
                return None

        name = self.entries["name"].get().strip()
        category = self.entries["category"].get().strip()
        status = self.status_var.get()
        if not name:
            messagebox.showwarning(
                "Missing information", "Enter a name for the pet."
            )
            return None

        return pet_id, name, category, status

    def add_pet(self) -> None:
        pet = self._read_form(require_id=False)
        if pet is None:
            return

        _pet_id, name, category, status = pet
        base_url = self._get_api_base_url()
        if base_url is None:
            return

        payload = {
            "name": name,
            "category": {"name": category} if category else None,
            "photoUrls": [],
            "status": status,
        }
        self._start_mutation(
            base_url,
            "POST",
            "/pet",
            payload,
            f"The API accepted the add request for {name}.",
            clear_fields=True,
        )

    def update_pet(self) -> None:
        selected = self.pet_table.selection()
        if not selected:
            messagebox.showwarning("No pet selected", "Select a pet to update.")
            return

        pet = self._read_form()
        if pet is None:
            return

        base_url = self._get_api_base_url()
        if base_url is None:
            return

        pet_id, name, category, status = pet
        payload = {
            "id": int(pet_id),
            "name": name,
            "category": {"name": category} if category else None,
            "photoUrls": [],
            "status": status,
        }
        self._start_mutation(
            base_url,
            "PUT",
            "/pet",
            payload,
            f"The API accepted the update request for {name}.",
        )

    def delete_pet(self) -> None:
        selected = self.pet_table.selection()
        if not selected:
            messagebox.showwarning("No pet selected", "Select a pet to delete.")
            return

        pet_id = selected[0]
        pet_name = self.pet_table.item(pet_id, "values")[1]
        base_url = self._get_api_base_url()
        if base_url is None:
            return

        self._start_mutation(
            base_url,
            "DELETE",
            f"/pet/{pet_id}",
            None,
            f"The API accepted the delete request for {pet_name}.",
            clear_fields=True,
        )

    def refresh_pets(self) -> None:
        base_url = self._get_api_base_url()
        if base_url is None:
            return

        self._run_api_operation(
            lambda: (
                "Pet list loaded from the API.",
                self._load_pets(base_url),
            ),
            show_errors=False,
        )

    def _get_api_base_url(self) -> str | None:
        base_url = self.api_base_url_var.get().strip().rstrip("/")
        try:
            parsed_url = urlsplit(base_url)
            parsed_url.port
        except ValueError:
            parsed_url = None

        if (
            parsed_url is None
            or parsed_url.scheme not in ("http", "https")
            or not parsed_url.netloc
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            messagebox.showwarning(
                "Invalid API URL",
                "Enter an HTTP or HTTPS base URL without credentials or a query string.",
            )
            self.api_base_url_entry.focus_set()
            return None
        return base_url

    def _start_mutation(
        self,
        base_url: str,
        method: str,
        path: str,
        payload: dict[str, object] | None,
        success_message: str,
        *,
        clear_fields: bool = False,
    ) -> None:
        def operation() -> tuple[str, list[PetRow] | None]:
            self._request(base_url, method, path, payload)
            try:
                pets = self._load_pets(base_url)
            except ApiError as error:
                return f"{success_message} Refresh failed: {error}", None
            return f"{success_message} Pet list refreshed.", pets

        self._run_api_operation(
            operation, clear_fields_on_success=clear_fields
        )

    def _run_api_operation(
        self,
        operation: Callable[[], tuple[str, list[PetRow] | None]],
        *,
        show_errors: bool = True,
        clear_fields_on_success: bool = False,
    ) -> None:
        if self._busy:
            return

        self._busy = True
        self._set_action_buttons_enabled(False)
        self._set_message("Request in progress...")

        def run_request() -> None:
            try:
                message, pets = operation()
            except ApiError as error:
                self.window.after(
                    0,
                    self._finish_api_operation,
                    None,
                    f"API request failed: {error}",
                    show_errors,
                    False,
                )
            else:
                self.window.after(
                    0,
                    self._finish_api_operation,
                    pets,
                    message,
                    False,
                    clear_fields_on_success,
                )

        threading.Thread(target=run_request, daemon=True).start()

    def _finish_api_operation(
        self,
        pets: list[PetRow] | None,
        message: str,
        show_error: bool,
        clear_fields: bool,
    ) -> None:
        if pets is not None:
            self._replace_pets(pets)
        if clear_fields:
            self.clear_fields()
        self._set_message(message)
        self._busy = False
        self._set_action_buttons_enabled(True)
        if show_error:
            messagebox.showerror("Petstore API error", message)

    def _replace_pets(self, pets: list[PetRow]) -> None:
        previous_selection = self.pet_table.selection()
        self.pet_table.delete(*self.pet_table.get_children())
        for pet_id, name, category, status in pets:
            self.pet_table.insert(
                "", "end", iid=pet_id, values=(pet_id, name, category, status)
            )
        if previous_selection and self.pet_table.exists(previous_selection[0]):
            self.pet_table.selection_set(previous_selection[0])
        self._update_count()

    @staticmethod
    def _load_pets(base_url: str) -> list[PetRow]:
        statuses = ("available", "pending", "sold")
        query = urlencode([("status", status) for status in statuses])
        response_body = PetStoreApp._request(
            base_url, "GET", f"/pet/findByStatus?{query}"
        )
        try:
            response = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ApiError("The API returned invalid JSON.") from error
        if not isinstance(response, list):
            raise ApiError("The API returned an unexpected pet-list response.")

        pets_by_id: dict[str, PetRow] = {}
        for pet in response:
            if (
                not isinstance(pet, dict)
                or pet.get("id") is None
                or not str(pet.get("id")).strip()
            ):
                raise ApiError("The API returned a pet without a valid ID.")
            pet_id = str(pet["id"])
            category = pet.get("category")
            category_name = category.get("name", "") if isinstance(category, dict) else ""
            pets_by_id[pet_id] = (
                pet_id,
                str(pet.get("name") or ""),
                str(category_name or ""),
                str(pet.get("status") or ""),
            )
        return list(pets_by_id.values())

    @staticmethod
    def _request(
        base_url: str,
        method: str,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> bytes:
        data = (
            json.dumps(payload).encode("utf-8")
            if payload is not None
            else None
        )
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            f"{base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            with urlopen(request, timeout=10) as response:
                return response.read()
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace").strip()
            reason = detail or error.reason
            raise ApiError(f"HTTP {error.code}: {reason}") from error
        except URLError as error:
            raise ApiError(f"Could not reach {base_url}: {error.reason}") from error
        except TimeoutError as error:
            raise ApiError(f"Request to {base_url} timed out.") from error

    def _set_action_buttons_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for button in self._action_buttons:
            button.configure(state=state)

    def clear_fields(self) -> None:
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.status_var.set("available")
        self.pet_table.selection_remove(*self.pet_table.selection())

    def _on_pet_selected(self, event: tk.Event) -> None:
        if event.widget is not self.pet_table:
            return

        selected = self.pet_table.selection()
        if not selected:
            return

        pet_id, name, category, status = self.pet_table.item(
            selected[0], "values"
        )
        for field, value in (
            ("id", pet_id),
            ("name", name),
            ("category", category),
        ):
            entry = self.entries[field]
            entry.delete(0, tk.END)
            entry.insert(0, value)
        self.status_var.set(status)

    def _set_message(self, message: str) -> None:
        self.message_var.set(message)

    def _update_count(self) -> None:
        count = len(self.pet_table.get_children())
        self.count_var.set(f"{count} pet{'s' if count != 1 else ''}")


def main() -> None:
    window = tk.Tk()
    PetStoreApp(window)
    window.mainloop()


if __name__ == "__main__":
    main()
