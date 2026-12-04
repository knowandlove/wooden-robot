// Loaded before each server. Closing the launcher must not leave orphan servers
// on Windows, where process.kill('SIGTERM') is an immediate termination.
if (process.channel) {
  let stopping = false;
  const shutdown = () => {
    if (stopping) return;
    stopping = true;
    setTimeout(
      () => process.exit(0),
      process.env.ROBOT_LOCAL_TOKEN ? 58000 : 2000,
    ).unref();
    if (!process.emit("SIGTERM")) process.exit(0);
  };
  process.on("message", (message) => {
    if (message?.type === "shutdown") shutdown();
  });
  process.on("disconnect", shutdown);
  process.channel.unref();
}
