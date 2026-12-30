import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import AboutPage from "./pages/AboutPage.vue";
import AdminPage from "./pages/AdminPage.vue";
import AnswersPage from "./pages/AnswersPage.vue";
import ClientsPage from "./pages/ClientsPage.vue";
import ConnectionsPage from "./pages/ConnectionsPage.vue";
import CustomerPage from "./pages/CustomerPage.vue";
import "./style.css";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "customer", component: CustomerPage },
    {
      path: "/admin",
      component: AdminPage,
      redirect: "/admin/clients",
      children: [
        { path: "clients/:id?", name: "clients", component: ClientsPage, props: true },
        { path: "connections", name: "connections", component: ConnectionsPage },
        { path: "answers/:id?", name: "answers", component: AnswersPage, props: true },
      ],
    },
    { path: "/about", name: "about", component: AboutPage },
    { path: "/:rest(.*)", redirect: "/" },
  ],
});

createApp(App).use(router).mount("#app");
