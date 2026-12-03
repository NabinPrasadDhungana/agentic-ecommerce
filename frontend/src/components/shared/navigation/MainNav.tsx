import React from "react";
import { Link } from "react-router-dom";

export default function MainNav() {
  const navLinks = [
    {
      label: "New Arrivals",
      href: "/products?sort=new",
    },
    {
      label: "Tops",
      href: "/products?category=Tops",
    },
    {
      label: "Bottoms",
      href: "/products?category=Bottoms",
    },
    {
      label: "Shoes",
      href: "/products?type=Footwear",
    },
    {
      label: "Sale",
      href: "/products?sale=true",
    },
  ];
  return (
    <nav id="main-nav">
      <ul>
        {navLinks.map((link) => (
          <li key={link.label}>
            <Link to={link.href}>{link.label}</Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
