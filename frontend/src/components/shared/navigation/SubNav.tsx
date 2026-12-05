import React from "react";
import { Link, useLocation } from "react-router-dom";
import Cart from "../cart/Cart";

export default function SubNav() {
  useLocation();
  const loggedIn = Boolean(localStorage.getItem("accessToken"));

  function handleLogout() {
    localStorage.removeItem("accessToken");
    window.location.assign("/login");
  }

  return (
    <nav id="sub-nav">
      <ul>
        <li>{!loggedIn && <Link to="/register">Register</Link>}</li>
        <li>{loggedIn && <Link to="/orders">Orders</Link>}</li>
        <li>Free Shipping on Orders Over US$ 100</li>
        <div className="flex gap-4">
          <li>
            {loggedIn ? (
              <a href="/login" onClick={handleLogout}>
                Logout
              </a>
            ) : (
              <Link to="/login">Login</Link>
            )}
          </li>
          <Cart />
        </div>
      </ul>
    </nav>
  );
}
