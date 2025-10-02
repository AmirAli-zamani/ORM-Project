class mod:
    class Field:
        def __init__(self, field_type, max_length=None, primary_key=False, auto_increment=False, null=True, default=None):
            self.field_type = field_type
            self.max_length = max_length
            self.primary_key = primary_key
            self.auto_increment = auto_increment
            self.null = null
            self.default = default

    class CharField(Field):
        def __init__(self, max_length, **kwargs):
            super().__init__(f"VARCHAR({max_length})", **kwargs)
            self.max_length = max_length

    class IntegerField(Field):
        def __init__(self, **kwargs):
            super().__init__("INTEGER", **kwargs)

    class BigIntegerField(Field):       
        def __init__(self, **kwargs):   
            super().__init__("BIGINT", **kwargs)

    class PositiveIntegerField(Field):
        def __init__(self, **kwargs):
            super().__init__("INTEGER CHECK({col} >= 0)", **kwargs)

    class TextField(Field):
        def __init__(self, **kwargs):
            super().__init__("TEXT", **kwargs)
    
    class BooleanField(Field):
        def __init__(self, **kwargs):
            super().__init__("BOOLEAN", **kwargs)

    class DateTimeField(Field):
        def __init__(self, **kwargs):
            super().__init__("DATETIME", **kwargs)

    class FloatField(Field):
        def __init__(self, **kwargs):
            super().__init__("REAL", **kwargs)

