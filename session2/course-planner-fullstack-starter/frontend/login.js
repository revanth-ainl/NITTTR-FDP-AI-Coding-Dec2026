const form = document.getElementById("login-form");
const errorEl = document.getElementById("login-error");

// Already signed in: go straight to the board.
fetch("/api/me").then((response) => {
  if (response.ok) location.replace("/");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorEl.textContent = "";
  const response = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      username: document.getElementById("username").value.trim(),
      password: document.getElementById("password").value,
    }),
  });
  if (response.ok) {
    location.replace("/");
  } else {
    errorEl.textContent = response.status === 401 ? "Wrong username or password." : "Sign-in failed. Please try again.";
  }
});
