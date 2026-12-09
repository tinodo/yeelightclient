namespace Yeelight
{
    using System;

    /// <summary>
    /// Limits on the text that a device sends.
    /// </summary>
    internal static class TextLimits
    {
        /// <summary>The most characters of a message of the wire that is logged: a message of a light is a few hundred characters, and the limit of a line is 64 KiB.</summary>
        public const int MaxLoggedLength = 4096;

        /// <summary>
        /// Cuts a message of the wire for the log: a device that is not one can send a line of 64 KiB again and again, and an application that
        /// keeps what it logs (an in-memory log, a service that stores it) must not be made to keep all of that.
        /// </summary>
        /// <param name="message">The message.</param>
        /// <param name="maxLength">The most characters to keep, at least one.</param>
        /// <returns>The message, or its start and the number of characters that were left out.</returns>
        public static string ForLog(string message, int maxLength = MaxLoggedLength)
        {
            ArgumentNullException.ThrowIfNull(message);
            if (message.Length <= maxLength)
            {
                return message;
            }

            var kept = Truncate(message, maxLength);
            return $"{kept}\u2026 [{message.Length - kept.Length} more characters]";
        }
        /// <summary>
        /// Cuts a text to at most <paramref name="maxLength"/> characters, never in the middle of a surrogate pair (an emoji in a name): half of
        /// one is not text, and breaks whatever it is written to.
        /// </summary>
        /// <param name="value">The text.</param>
        /// <param name="maxLength">The most characters, at least one.</param>
        /// <returns>The text, or its start.</returns>
        public static string Truncate(string value, int maxLength)
        {
            ArgumentNullException.ThrowIfNull(value);
            ArgumentOutOfRangeException.ThrowIfLessThan(maxLength, 1);

            if (value.Length <= maxLength)
            {
                return value;
            }

            var length = char.IsHighSurrogate(value[maxLength - 1]) && char.IsLowSurrogate(value[maxLength]) ? maxLength - 1 : maxLength;
            return value[..length];
        }
    }
}
