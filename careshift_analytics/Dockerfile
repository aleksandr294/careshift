FROM careshift-base:latest

WORKDIR /app/careshift_analytics/

COPY . .

RUN poetry export --without-hashes -f requirements.txt --output requirements.txt \
    && pip install --no-cache-dir -r requirements.txt

RUN chmod +x /app/careshift_analytics/entrypoint.sh  && chown -R appuser:appuser /app

USER appuser

CMD /app/careshift_analytics/entrypoint.sh