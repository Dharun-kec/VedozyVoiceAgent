import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";

const WIDGET_ROOT_ID = "vedozy-chat-widget-root";

function initVedozyChat(options = {}) {
  let container = document.getElementById(WIDGET_ROOT_ID);

  if (!container) {
    container = document.createElement("div");
    container.id = WIDGET_ROOT_ID;
    document.body.appendChild(container);
  }

  if (container.dataset.initialized === "true") {
    return;
  }

  container.dataset.initialized = "true";

  const root = createRoot(container);

  root.render(
    <React.StrictMode>
      <App embedded={true} {...options} />
    </React.StrictMode>
  );

  return {
    destroy() {
      root.unmount();
      container.remove();
    },
  };
}

window.VedozyChat = {
  init: initVedozyChat,
};