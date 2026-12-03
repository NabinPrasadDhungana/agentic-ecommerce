import React, { useContext, useState } from "react";
import { Button, ButtonGroup, IconButton, Typography } from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import RemoveIcon from "@mui/icons-material/Remove";
import { CartContext } from "../../../../App";
import { Product } from "../../../../types/types";
import { addToCart, CartError } from "../../../../services/Cart";

interface IAddToCart {
  product: Product;
  sizeId: number | null;
  disabled?: boolean;
}

export default function AddToCart({ product, sizeId, disabled }: IAddToCart) {
  const { setCart } = useContext(CartContext);
  const [quantity, setQuantity] = useState(1);
  const [status, setStatus] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const maxForSize = product.sizes.find((s) => s.size_id === sizeId)?.stock_quantity ?? 0;
  const cappedQuantity = Math.min(quantity, Math.max(maxForSize, 1));

  async function handleAdd() {
    if (sizeId === null || disabled || busy) return;
    setBusy(true);
    setStatus(null);
    try {
      const items = await addToCart(product.id, sizeId, cappedQuantity);
      setCart(items);
      setStatus({ kind: "ok", text: `Added ${cappedQuantity} to your cart` });
    } catch (err) {
      const message = err instanceof CartError ? err.message : "Could not add to cart";
      setStatus({ kind: "error", text: message });
    } finally {
      setBusy(false);
    }
  }

  if (!product.inStock) {
    return (
      <Button variant="contained" disabled>
        Out of Stock
      </Button>
    );
  }

  return (
    <div className="flex flex-col gap-2 items-start">
      <div className="flex items-center gap-3">
        <Typography variant="body2" color="text.secondary">
          Qty
        </Typography>
        <ButtonGroup size="small" aria-label="quantity">
          <IconButton
            aria-label="decrease quantity"
            disabled={cappedQuantity <= 1}
            onClick={() => setQuantity((q) => Math.max(1, q - 1))}
          >
            <RemoveIcon fontSize="small" />
          </IconButton>
          <Typography sx={{ minWidth: 32, textAlign: "center", lineHeight: "32px" }}>
            {cappedQuantity}
          </Typography>
          <IconButton
            aria-label="increase quantity"
            disabled={cappedQuantity >= maxForSize}
            onClick={() => setQuantity((q) => Math.min(maxForSize, q + 1))}
          >
            <AddIcon fontSize="small" />
          </IconButton>
        </ButtonGroup>
        <Typography variant="caption" color="text.secondary">
          {maxForSize} in stock
        </Typography>
      </div>

      <Button
        variant="contained"
        onClick={handleAdd}
        disabled={disabled || busy || sizeId === null}
      >
        {busy ? "Adding…" : "Add To Cart"}
      </Button>

      {status && (
        <Typography variant="caption" color={status.kind === "error" ? "error" : "success"}>
          {status.text}
        </Typography>
      )}
      {sizeId === null && !status && (
        <Typography variant="caption" color="text.secondary">
          Choose a size first
        </Typography>
      )}
    </div>
  );
}
