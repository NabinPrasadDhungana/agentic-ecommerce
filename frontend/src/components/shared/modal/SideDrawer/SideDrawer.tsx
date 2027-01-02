import * as React from "react";
import Box from "@mui/material/Box";
import Drawer from "@mui/material/Drawer";
import Divider from "@mui/material/Divider";
import CloseIcon from "@mui/icons-material/Close";

import { Typography } from "@mui/material";

type Anchor = "right";

export default function SideDrawer({ title, open, setOpen, children }: any) {
  const toggleDrawer =
    (open: boolean) => (event: React.KeyboardEvent | React.MouseEvent) => {
      if (
        event.type === "keydown" &&
        ((event as React.KeyboardEvent).key === "Tab" ||
          (event as React.KeyboardEvent).key === "Shift")
      ) {
        return;
      }

      setOpen(open);
    };

  const list = (anchor: Anchor) => (
    <Box sx={{ width: 500, height: "100%" }} role="presentation">
      <div
        style={{
          height: "auto",
          padding: 10,
          display: "flex",
          width: "100%",
          justifyContent:"space-between",
          alignItems: "center",
        }}
      >
        <Typography fontWeight={600}>{title}</Typography>
        <button onClick={toggleDrawer(false)}>
          <CloseIcon />
        </button>
      </div>
      <Divider/>
      <Box sx={{ padding: 4, height: "92%", position: "relative" }}>{children}</Box>
    </Box>
  );

  return (
    <div>
      <Drawer anchor={"right"} open={open} onClose={toggleDrawer(false)}>
        {list("right")}
      </Drawer>
    </div>
  );
}
