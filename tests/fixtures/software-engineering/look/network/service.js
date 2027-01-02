const asked = new URL(location.href).searchParams;
fetch(`http://${asked.get("at")}:${asked.get("port")}/`);
