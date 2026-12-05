import React from "react";
import { Link } from "react-router-dom";
import {
  Typography,
  Box,
  Divider,
  Button,
  Chip,
  Alert,
  Skeleton,
} from "@mui/material";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";
import ShoppingBagOutlinedIcon from "@mui/icons-material/ShoppingBagOutlined";

import { getMyOrders, IOrder } from "../../services/Order";
import { resolveImageUrl } from "../../constants";

const formatWhen = (iso: string) => {
  const d = new Date(iso);
  return {
    date: d.toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    }),
    time: d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }),
  };
};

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
        <section>
          <Box sx={{ maxWidth: 720, mx: "auto", py: 5, textAlign: "center" }}>
            <ShoppingBagOutlinedIcon
              sx={{ fontSize: 46, color: "text.secondary", mb: 1 }}
            />
            <Typography variant="h5" fontWeight={700} gutterBottom>
              Order history
            </Typography>
            <Typography color="text.secondary" sx={{ mb: 3 }}>
              Log in to see everything you&apos;ve ordered.
            </Typography>
            <Button component={Link} to="/login" variant="contained">
              Log in
            </Button>
          </Box>
        </section>
      </main>
    );
  }

  return (
    <main>
      <section>
        <Box sx={{ maxWidth: 760, mx: "auto", textAlign: "left" }}>
          <Typography variant="h5" fontWeight={700}>
            Order history
          </Typography>
          <Typography
            color="text.secondary"
            fontSize={14}
            sx={{ mb: 0.5, minHeight: 20 }}
          >
            {orders
              ? `${orders.length} order${orders.length === 1 ? "" : "s"} · newest first`
              : "\u00a0"}
          </Typography>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          {!orders && !error && (
            <>
              {[0, 1].map((i) => (
                <Box
                  key={i}
                  sx={{
                    border: "1px solid #e5e7eb",
                    borderRadius: 2,
                    p: 2.5,
                    mb: 2,
                  }}
                >
                  <Skeleton width={140} height={22} />
                  <Skeleton width="100%" height={44} sx={{ mt: 1 }} />
                  <Skeleton width="40%" height={22} sx={{ ml: "auto", mt: 1 }} />
                </Box>
              ))}
            </>
          )}

          {orders && orders.length === 0 && (
            <Box sx={{ textAlign: "center", py: 7 }}>
              <ReceiptLongOutlinedIcon
                sx={{ fontSize: 46, color: "text.secondary", mb: 1 }}
              />
              <Typography variant="h6" fontWeight={600} gutterBottom>
                No orders yet
              </Typography>
              <Typography color="text.secondary" sx={{ mb: 3 }}>
                When you place an order, it will show up here.
              </Typography>
              <Button component={Link} to="/products" variant="contained">
                Start shopping
              </Button>
            </Box>
          )}

          {orders?.map((order) => {
            const { date, time } = formatWhen(order.created_at);
            return (
              <Box
                key={order.id}
                sx={{
                  border: "1px solid #e5e7eb",
                  borderRadius: 2,
                  p: 2.5,
                  mb: 2,
                  backgroundColor: "#ffffff",
                  transition: "box-shadow 0.15s ease",
                  "&:hover": { boxShadow: "0 4px 14px rgba(0,0,0,0.07)" },
                }}
              >
                <Box
                  sx={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 1,
                  }}
                >
                  <Box>
                    <Typography fontWeight={700} fontSize={15}>
                      {date}
                    </Typography>
                    <Typography fontSize={12.5} color="text.secondary">
                      {time}
                    </Typography>
                  </Box>
                  <Chip
                    label={`${order.item_count} item${order.item_count === 1 ? "" : "s"}`}
                    size="small"
                    variant="outlined"
                    sx={{ color: "text.secondary" }}
                  />
                </Box>

                <Divider sx={{ my: 1.5 }} />

                {order.items.map((item, idx) => (
                  <Box
                    key={`${item.product_id}-${idx}`}
                    sx={{
                      display: "flex",
                      alignItems: "center",
                      gap: 1.5,
                      py: 0.75,
                    }}
                  >
                    {item.image_url ? (
                      <Box
                        component="img"
                        src={resolveImageUrl(item.image_url)}
                        alt=""
                        sx={{
                          width: 46,
                          height: 46,
                          objectFit: "cover",
                          borderRadius: 1.5,
                          border: "1px solid #e5e7eb",
                          flexShrink: 0,
                        }}
                      />
                    ) : (
                      <Box
                        sx={{
                          width: 46,
                          height: 46,
                          borderRadius: 1.5,
                          border: "1px solid #e5e7eb",
                          backgroundColor: "#f3f4f6",
                          flexShrink: 0,
                        }}
                      />
                    )}
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Typography fontSize={14} fontWeight={600}>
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
                      </Typography>
                      <Typography fontSize={12.5} color="text.secondary">
                        Qty {item.quantity} · ${item.unit_price.toFixed(2)} each
                      </Typography>
                    </Box>
                    <Typography
                      fontWeight={600}
                      fontSize={14}
                      sx={{ whiteSpace: "nowrap" }}
                    >
                      ${item.line_total.toFixed(2)}
                    </Typography>
                  </Box>
                ))}

                <Divider sx={{ my: 1.5 }} />
                <Box sx={{ display: "flex", justifyContent: "flex-end" }}>
                  <Typography fontWeight={700} fontSize={16}>
                    Total ${order.total.toFixed(2)}
                  </Typography>
                </Box>
              </Box>
            );
          })}
        </Box>
      </section>
    </main>
  );
}
