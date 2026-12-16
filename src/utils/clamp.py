def clamp_position(position: int, max_value: int, cushion: int=0) -> int:
    ''' Clamps the position within the given minimum and maximum bounds '''

    # Clamp the position
    if position < cushion:
        position = cushion
    elif position > max_value - cushion:
        position = max_value - cushion

    return position
