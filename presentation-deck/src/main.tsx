import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/500.css";
import "@fontsource/jetbrains-mono/600.css";
import "@fontsource/jetbrains-mono/700.css";
import "./styles.css";
import { Deck } from "./Deck";
import { Presenter } from "./Presenter";

const isPresenter = new URLSearchParams(window.location.search).has("presenter");

createRoot(document.getElementById("root")!).render(<StrictMode>{isPresenter ? <Presenter /> : <Deck />}</StrictMode>);
