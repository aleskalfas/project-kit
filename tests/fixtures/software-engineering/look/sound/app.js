import { describe } from "./parts/describe.js";
import { drawWhenSeen } from "./parts/late.js";

drawWhenSeen(document.getElementById("late"));

const menu = document.getElementById("menu");
const toggle = document.getElementById("menu-toggle");
toggle.addEventListener("click", () => {
  menu.hidden = !menu.hidden;
  toggle.setAttribute("aria-expanded", String(!menu.hidden));
});

const repairs = await (await fetch("data/repairs.json")).json();
document.getElementById("status").textContent = `${repairs.length} repairs`;
const show = document.createElement("button");
show.type = "button";
show.textContent = "Show the repairs";
show.addEventListener("click", () => {
  const list = document.getElementById("list");
  list.replaceChildren(...repairs.map((repair) => {
    const item = document.createElement("li");
    item.textContent = describe(repair);
    return item;
  }));
});
document.getElementById("status").after(show);
