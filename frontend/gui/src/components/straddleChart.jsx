import React from "react";
import { Typography } from "@mui/material";
import { PageShell, StickyHead } from "../ui/Glass";
import StraddleView from "./straddleView";

/** The Straddle Chart page: ATM straddles and strangles of the index options, live and recorded. */
export default function StraddleChart({ api }) {
  return <PageShell className="straddle-page" maxWidth={1760}>
    <StickyHead sx={{ mb: 1 }}>
      <Typography variant="h1" component="h1" sx={{ fontSize: { xs: "1.4rem", md: "1.55rem" } }}>Straddle Chart</Typography>
    </StickyHead>
    <StraddleView api={api} />
  </PageShell>;
}
