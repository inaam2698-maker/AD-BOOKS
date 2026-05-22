/* sidebar.js - toggles the slide-out navigation sidebar */

(function() {
  const toggleBtn = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('sidebar');
  if (!toggleBtn || !sidebar) return;

  // Toggle sidebar visibility
  toggleBtn.addEventListener('click', function (e) {
    e.stopPropagation();
    sidebar.classList.toggle('show');
  });

  // Hide sidebar when a link is clicked
  const links = sidebar.querySelectorAll('.sidebar-link');
  links.forEach(function (link) {
    link.addEventListener('click', function () {
      sidebar.classList.remove('show');
    });
  });

  // Optional: hide sidebar when clicking outside of it
  document.addEventListener('click', function (e) {
    if (!sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
      sidebar.classList.remove('show');
    }
  });
})();
