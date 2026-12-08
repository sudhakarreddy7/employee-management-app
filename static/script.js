const searchInput = document.getElementById("searchInput");
const employeeTable = document.getElementById("employeeTable");

searchInput.addEventListener("input", function () {
    const searchText = this.value.toLowerCase();

    employeeTable.querySelectorAll("tr").forEach(function (row) {
        row.style.display = row.textContent.toLowerCase().includes(searchText)
            ? ""
            : "none";
    });
});
