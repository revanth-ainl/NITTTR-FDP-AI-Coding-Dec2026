// Placeholder access check for the demo. A real portal checks the session on the server.
if (sessionStorage.getItem('role') !== 'staff') {
  document.documentElement.dataset.guard = 'not-signed-in';
}
