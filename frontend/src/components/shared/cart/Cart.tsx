import React, { useContext, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ShoppingBagOutlinedIcon from "@mui/icons-material/ShoppingBagOutlined";
import DeleteIcon from "@mui/icons-material/Delete";
import AddIcon from "@mui/icons-material/Add";
import RemoveIcon from "@mui/icons-material/Remove";
import { Typography, Box, Button, IconButton, Divider, Alert } from "@mui/material";

import SideDrawer from "../modal/SideDrawer/SideDrawer";
import { resolveImageUrl } from "../../../constants";
import { CartContext } from "../../../App";
import {
  getCart,
  updateCartItem,
  removeCartItem,
  checkout,
  CartError,
  ICheckoutResult,
} from "../../../services/Cart";

const TAX_RATE = 0.07;

export default function Cart() {
  const [open, setOpen] = useState(false);
  const { cart, setCart } = useContext(CartContext);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [order, setOrder] = useState<ICheckoutResult | null>(null);
  const navigate = useNavigate();

  // Refresh from the server whenever the drawer opens
  useEffect(() => {
    if (!open) return;
    getCart()
      .then(setCart)
      .catch(() => {});
  }, [open, setCart]);

  const subtotal = cart.reduce((sum, item) => sum + item.line_total, 0);
  const tax = subtotal * TAX_RATE;
  const total = subtotal + tax;
  const itemCount = cart.reduce((sum, item) => sum + item.quantity, 0);

  async function changeQuantity(itemId: number, quantity: number) {
    setError("");
    try {
      setCart(await updateCartItem(itemId, quantity));
    } catch (err) {
      setError(err instanceof CartError ? err.message : "Could not update quantity");
    }
  }

  async function removeItem(itemId: number) {
    setError("");
    try {
      setCart(await removeCartItem(itemId));
    } catch (err) {
      setError(err instanceof CartError ? err.message : "Could not remove item");
    }
  }

  async function handleCheckout() {
    setBusy(true);
    setError("");
    try {
      const result = await checkout();
      setOrder(result);
      setCart([]);
    } catch (err) {
      setError(err instanceof CartError ? err.message : "Checkout failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        className="hover:opacity-70 relative"
        aria-label={`Cart, ${itemCount} items`}
        onClick={() => {
          setOpen(!open);
          setOrder(null);
          setError("");
        }}
      >
        <ShoppingBagOutlinedIcon />
        {itemCount > 0 && (
          <span className="absolute -top-2 -right-2 rounded-full bg-red-600 text-white text-xs px-1.5">
            {itemCount}
          </span>
        )}
      </button>

      <SideDrawer open={open} setOpen={setOpen} title="Your Cart">
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {order ? (
          <Alert severity="success" sx={{ mb: 2 }}>
            Order #{order.order_id} placed — {order.item_count} item(s), ${order.total.toFixed(2)}
          </Alert>
        ) : cart.length === 0 ? (
          <Typography color="text.secondary">Your cart is empty.</Typography>
        ) : (
          cart.map((item) => (
            <div key={item.id} className="border p-2 flex items-center gap-2 mb-2">
              <figure>
                <img
                  width={80}
                  src={resolveImageUrl(item.image_url)}
                  alt={item.product_name}
                />
              </figure>
              <div className="flex-1">
                <Typography>{item.product_name}</Typography>
                <Typography color={"gray"}>Size {item.size}</Typography>
                <Typography fontWeight={600} fontSize={14}>
                  ${item.price.toFixed(2)} each
                </Typography>
                <div className="flex items-center gap-1 mt-1">
                  <IconButton
                    size="small"
                    aria-label={`Decrease quantity of ${item.product_name}`}
                    onClick={() => changeQuantity(item.id, item.quantity - 1)}
                  >
                    <RemoveIcon fontSize="small" />
                  </IconButton>
                  <Typography sx={{ minWidth: 24, textAlign: "center" }}>
                    {item.quantity}
                  </Typography>
                  <IconButton
                    size="small"
                    aria-label={`Increase quantity of ${item.product_name}`}
                    disabled={item.quantity >= item.stock_quantity}
                    onClick={() => changeQuantity(item.id, item.quantity + 1)}
                  >
                    <AddIcon fontSize="small" />
                  </IconButton>
                  <IconButton
                    size="small"
                    aria-label={`Remove ${item.product_name}`}
                    onClick={() => removeItem(item.id)}
                  >
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </div>
                {item.quantity >= item.stock_quantity && (
                  <Typography variant="caption" color="text.secondary">
                    Max stock reached
                  </Typography>
                )}
              </div>
              <Typography fontWeight={600}>${item.line_total.toFixed(2)}</Typography>
            </div>
          ))
        )}

        {!order && cart.length > 0 && (
          <Box
            sx={{
              padding: 4,
              position: "absolute",
              bottom: 0,
              left: 0,
              width: "100%",
              bgcolor: "background.paper",
            }}
          >
            <Typography>Subtotal: ${subtotal.toFixed(2)}</Typography>
            <Typography>Tax: ${tax.toFixed(2)}</Typography>
            <Typography variant="h5">Total: ${total.toFixed(2)}</Typography>
            <Divider sx={{ my: 1 }} />
            <Button variant="contained" fullWidth disabled={busy} onClick={handleCheckout}>
              {busy ? "Placing order…" : "Checkout"}
            </Button>
          </Box>
        )}

        {order && (
          <Box sx={{ padding: 4, position: "absolute", bottom: 0, left: 0, width: "100%" }}>
            <Button
              variant="contained"
              fullWidth
              sx={{ mb: 1 }}
              onClick={() => {
                setOpen(false);
                navigate("/orders");
              }}
            >
              View my orders
            </Button>
            <Button variant="outlined" fullWidth onClick={() => setOrder(null)}>
              Continue shopping
            </Button>
          </Box>
        )}
      </SideDrawer>
    </>
  );
}
