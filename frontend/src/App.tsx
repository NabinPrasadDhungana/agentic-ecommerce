import React, { useState, useEffect, createContext } from "react";
import "./App.css";

import Navigation from "./components/shared/navigation/Navigation";
import AgentChatWidget from "./components/shared/AgentChatWidget";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

//Page Imports
import Products from "./pages/product/Products";
import ProductPage from "./pages/product/ProductPage";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import Orders from "./pages/order/Orders";
import { ICartContext, ICartItem } from './types/CartTypes';
import { getCart } from "./services/Cart";

export const CartContext = createContext<ICartContext>({
  cart: [],
  setCart: () => {}  // Placeholder function
});

function App() {
  const [cart, setCart] = useState<ICartItem[]>([]);

  // Hydrate the cart from the server so it survives a refresh
  useEffect(() => {
    if (!localStorage.getItem("accessToken")) return;
    getCart()
      .then(setCart)
      .catch(() => {
        /* not logged in or unreachable — leave the cart empty */
      });
  }, []);
  return (
    <div className="App">
      <CartContext.Provider value={{cart, setCart}}>
        <BrowserRouter>
          <Navigation />
          <Routes>
            <Route path="/" element={<Navigate to="/products" replace />}></Route>
            <Route path="/register" element={<Register />}></Route>
            <Route path="/login" element={<Login />}></Route>
            <Route path="/products" element={<Products />}></Route>
            <Route path="/orders" element={<Orders />}></Route>
            <Route
              path="/products/:productID/"
              element={<ProductPage />}
            ></Route>
            {/* Category links have no dedicated pages yet — land on the catalog */}
            <Route path="*" element={<Navigate to="/products" replace />}></Route>
          </Routes>
          <AgentChatWidget />
        </BrowserRouter>
      </CartContext.Provider>
    </div>
  );
}

export default App;
