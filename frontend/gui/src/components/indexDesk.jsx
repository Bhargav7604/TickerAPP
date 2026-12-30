import React from "react";
import { Box } from "@mui/material";
import { useTheme } from "../theme";

// The Index desk (developer package, 30 Dec 2026) is a finished page of its own, so it shows in a frame: the styles of
// the two pages must not mix. It follows the site's light or dark look and then hides its own light and dark button.
export default function IndexDesk() {
  const { theme } = useTheme();
  return <Box component="iframe" src={`/index-desk.html?theme=${theme === "dark" ? "dark" : "light"}`} title="Index desk" allow="screen-wake-lock"
    sx={{ display: "block", border: 0, width: "100%", height: "calc(100dvh - 110px)", minHeight: { xs: 740, md: 620 } }} />;
}
