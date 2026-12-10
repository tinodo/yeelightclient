namespace Yeelight.Tests.Unit
{
    using System;
    using Xunit;

    /// <summary>
    /// What the client does with text that a device decides the length of: a message of the wire that goes to the log is cut when it is far longer
    /// than any light sends (the limit of a line is 64 KiB), so that an application that keeps its log cannot be made to keep all of it.
    /// </summary>
    public class TextLimitsTests
    {
        [Fact]
        public void AMessageThatAnyLightCouldSend_IsLoggedAsItIs()
        {
            var message = "{\"id\":1,\"result\":[\"" + new string('x', TextLimits.MaxLoggedLength - 100) + "\"]}";

            Assert.Same(message, TextLimits.ForLog(message));
            Assert.Equal(string.Empty, TextLimits.ForLog(string.Empty));
        }

        [Fact]
        public void AMessageThatIsTooLong_IsCut_AndTheCutIsSaid()
        {
            var message = new string('x', 65_000);

            var logged = TextLimits.ForLog(message);

            Assert.StartsWith(new string('x', TextLimits.MaxLoggedLength) + "\u2026", logged, StringComparison.Ordinal);
            Assert.EndsWith($"[{65_000 - TextLimits.MaxLoggedLength} more characters]", logged, StringComparison.Ordinal);
            Assert.True(logged.Length < TextLimits.MaxLoggedLength + 64);
        }

        [Fact]
        public void TheCut_IsNeverInTheMiddleOfASurrogatePair()
        {
            var message = new string('a', 9) + "\U0001F4A1" + new string('b', 20);

            var logged = TextLimits.ForLog(message, 10);

            Assert.StartsWith(new string('a', 9) + "\u2026 [22 more characters]", logged, StringComparison.Ordinal);
            Assert.DoesNotContain('\uD83D', logged);
        }

        [Fact]
        public void ANullMessage_IsRefused()
        {
            Assert.Throws<ArgumentNullException>(() => TextLimits.ForLog(null!));
        }
    }
}
