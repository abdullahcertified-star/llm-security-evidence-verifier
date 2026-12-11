def start_server(app) -> None:
    app.run(host='127.0.0.1', port=5000, debug=True)
