import React from "react";
import { Link } from "react-router-dom";
import { Typography, Box, Divider, Button } from "@mui/material";

import { getMyOrders, IOrder } from "../../services/Order";

export default function Orders() {
  const [orders, setOrders] = React.useState<IOrder[] | null>(null);
  const [error, setError] = React.useState("");
  const loggedIn = Boolean(localStorage.getItem("accessToken"));

  React.useEffect(() => {
    if (!loggedIn) return;
    getMyOrders()
      .then(setOrders)
      .catch((err) => setError(err.message));
  }, [loggedIn]);

  if (!loggedIn) {
    return (
      <main>
        <Box sx={{ maxWidth: 800, mx: "auto", p: 4, textAlign: "center" }}>
          <Typography variant="h5" gutterBottom>
            Order history
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 2 }}>
            Log in to see your orders.
          </Typography>
          <Button component={Link} to="/login" variant="contained">
            Log in
          </Button>
        </Box>
      </main>
    );
  }

  return (
    <main>
      <Box sx={{ maxWidth: 800, mx: "auto", p: 3 }}>
        <Typography variant="h5" gutterBottom>
          Order history
        </Typography>

        {error && (
          <Typography color="error" sx={{ mb: 2 }}>
            {error}
          </Typography>
        )}

        {!orders && !error && (
          <Typography color="text.secondary">Loading…</Typography>
        )}

        {orders && orders.length === 0 && (
          <Typography color="text.secondary">
            You haven't placed any orders yet.
          </Typography>
        )}

        {orders?.map((order) => (
          <Box
            key={order.id}
            sx={{
              border: "1px solid #e5e7eb",
              borderRadius: 2,
              p: 2,
              mb: 2,
              textAlign: "left",
            }}
          >
            <Box
              sx={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
                mb: 1,
              }}
            >
              <Typography fontWeight={700}>Order #{order.id}</Typography>
              <Typography color="text.secondary" fontSize={13}>
                {new Date(order.created_at).toLocaleString()}
              </Typography>
            </Box>
            <Divider sx={{ mb: 1 }} />

            {order.items.map((item, idx) => (
              <Box
                key={`${item.product_id}-${idx}`}
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  gap: 2,
                  py: 0.5,
                }}
              >
                <Typography fontSize={14}>
                  {item.slug ? (
                    <Link
                      to={`/products/${item.slug}`}
                      style={{ color: "#2563eb", textDecoration: "none" }}
                    >
                      {item.product_name}
                    </Link>
                  ) : (
                    item.product_name
                  )}
                  {" × "}
                  {item.quantity}
                </Typography>
                <Typography fontSize={14} sx={{ whiteSpace: "nowrap" }}>
                  ${item.line_total.toFixed(2)}
                </Typography>
              </Box>
            ))}

            <Divider sx={{ my: 1 }} />
            <Box
              sx={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
              }}
            >
              <Typography color="text.secondary" fontSize={13}>
                {order.item_count} item(s)
              </Typography>
              <Typography fontWeight={700}>
                Total: ${order.total.toFixed(2)}
              </Typography>
            </Box>
          </Box>
        ))}
      </Box>
    </main>
  );
}
