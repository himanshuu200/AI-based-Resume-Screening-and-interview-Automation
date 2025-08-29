import React from "react";
import "./NavBar.css";

const Navbar = () => {
  return (
    <nav className="navbar">
      <div className="logo">AI Recruitment</div>
      <div className="nav-menu">
        <a href="#">Dashboard</a>
        <a href="#">Files</a>
        <a href="#">Settings</a>
      </div>
    </nav>
  );
};

export default Navbar;
